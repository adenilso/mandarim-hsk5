#!/usr/bin/env python3
"""Gera MP3 de mandarim para o baralho HSK 5 com a CLI edge-tts.

O JSON de entrada é frases_hsk5_com_hsk4.json. O nome de cada MP3
é o ID estável do registro. Requer Python 3.9+ e edge-tts no PATH.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KIND = "palavras"
FIELD = "hanzi"
ROOT = Path(__file__).resolve().parent
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"
ID_RE = re.compile(r"hsk5-[0-9]{4}\Z")


def parse_args():
    p = argparse.ArgumentParser(description=f"Gera áudio de {KIND} do HSK 5.")
    p.add_argument("--data", type=Path, default=ROOT / "frases_hsk5_com_hsk4.json",
                   help="Arquivo JSON; padrão: ao lado do script")
    p.add_argument("--output", type=Path,
                   help=f"Pasta final dos MP3; padrão: audio/{KIND}/ ao lado do JSON")
    p.add_argument("--voice", default=DEFAULT_VOICE)
    p.add_argument("--rate", default="+0%", help="Velocidade, ex.: --rate=-15%%")
    p.add_argument("--ids", nargs="+", help="IDs específicos, ex.: hsk5-0001 hsk5-0002")
    p.add_argument("--limit", type=int, help="Seleciona os N primeiros registros após --ids")
    p.add_argument("--delay", type=float, default=0.5, help="Pausa entre chamadas, em segundos")
    p.add_argument("--retries", type=int, default=3, help="Tentativas por registro")
    p.add_argument("--timeout", type=float, default=90, help="Limite por tentativa em segundos")
    p.add_argument("--force", action="store_true", help="Gera novamente os arquivos selecionados")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true", help="Lista pendências sem gerar arquivos")
    g.add_argument("--check", action="store_true", help="Verifica arquivos sem consultar o serviço")
    a = p.parse_args()
    if (a.limit is not None and a.limit < 1) or a.retries < 1 or a.timeout <= 0 or a.delay < 0:
        p.error("Limite, tentativas e timeout devem ser positivos; delay não pode ser negativo.")
    if not re.fullmatch(r"[+-][0-9]+%", a.rate):
        p.error("A velocidade deve ter o formato +0% ou -15%.")
    return a


def load_records(path):
    obj = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = obj["palavras"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("A propriedade palavras deve ser uma lista não vazia.")
    ids = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Registro inválido.")
        key = row.get("id")
        if not isinstance(key, str) or not ID_RE.fullmatch(key):
            raise ValueError(f"ID inválido: {key!r}")
        if key in ids:
            raise ValueError(f"ID duplicado: {key}")
        ids.add(key)
        for field in ("hanzi", FIELD):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"Campo {field} ausente em {key}.")
    return rows


def signature(text, voice, rate):
    raw = json.dumps([text, voice, rate], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def mp3_ok(path):
    # Verificação estrutural inicial; não substitui decodificação nem revisão de pronúncia.
    try:
        if path.stat().st_size < 256:
            return False
        with path.open("rb") as f:
            head = f.read(3)
        return head.startswith(b"ID3") or (len(head) >= 2 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
    except OSError:
        return False


def read_manifest(path):
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        if obj.get("kind") != KIND or not isinstance(obj.get("files"), dict):
            raise ValueError("manifesto inválido")
        return obj["files"]
    except (OSError, ValueError, AttributeError) as exc:
        if path.exists():
            print(f"Aviso: não foi possível ler {path}: {exc}.", file=sys.stderr)
        return {}


def write_manifest(path, files):
    obj = {"version": 1, "kind": KIND, "files": dict(sorted(files.items()))}
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".manifest-", suffix=".tmp", delete=False) as f:
            tmp = Path(f.name)
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def ready(row, output, manifest, voice, rate):
    key = row["id"]
    path = output / (key + ".mp3")
    entry = manifest.get(key)
    return (isinstance(entry, dict)
            and entry.get("signature") == signature(row[FIELD], voice, rate)
            and mp3_ok(path)
            and path.stat().st_size == entry.get("bytes"))


def generate(exe, row, dest, a):
    for attempt in range(1, a.retries + 1):
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".audio-",
                                             suffix=".mp3", delete=False) as f:
                tmp = Path(f.name)
            result = subprocess.run(
                [exe, "--voice", a.voice, "--rate=" + a.rate,
                 "--text", row[FIELD], "--write-media", str(tmp)],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                encoding="utf-8", errors="replace", timeout=a.timeout, check=True)
            if not mp3_ok(tmp):
                raise RuntimeError("O serviço não retornou um MP3 válido.")
            tmp.replace(dest)
            return True
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            err = getattr(exc, "stderr", None) or str(exc)
            print(f"  {row['id']}: tentativa {attempt}/{a.retries}: {str(err).strip()[-500:]}",
                  file=sys.stderr, flush=True)
            if attempt < a.retries:
                time.sleep(max(a.delay, min(30, 2 ** attempt)))
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
    return False


def main():
    a = parse_args()
    try:
        rows = load_records(a.data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Erro no JSON: {exc}", file=sys.stderr)
        return 2
    if a.ids:
        unknown = set(a.ids) - {r["id"] for r in rows}
        if unknown:
            print("IDs desconhecidos: " + ", ".join(sorted(unknown)), file=sys.stderr)
            return 2
        wanted = set(a.ids)
        rows = [r for r in rows if r["id"] in wanted]
    if a.limit is not None:
        rows = rows[:a.limit]
    output = a.output or a.data.resolve().parent / "audio" / KIND
    manifest_path = output / "manifest.json"
    manifest = read_manifest(manifest_path)
    pending = [r for r in rows if (a.force and not a.check) or not ready(r, output, manifest, a.voice, a.rate)]
    print(f"{KIND}: {len(rows)} selecionadas | {len(rows) - len(pending)} prontas | {len(pending)} pendentes")
    if a.check or a.dry_run:
        for r in pending:
            print(f"{r['id']}.mp3\t{r[FIELD]}")
        return int(a.check and bool(pending))
    if not pending:
        return 0
    exe = shutil.which("edge-tts")
    if not exe:
        print("CLI edge-tts não encontrada. Instale com: pipx install edge-tts", file=sys.stderr)
        return 2
    output.mkdir(parents=True, exist_ok=True)
    failures = []
    for i, row in enumerate(pending, 1):
        key = row["id"]
        filename = key + ".mp3"
        dest = output / filename
        print(f"[{i}/{len(pending)}] {key}  {row[FIELD]}", flush=True)
        if generate(exe, row, dest, a):
            manifest[key] = {
                "file": filename,
                "signature": signature(row[FIELD], a.voice, a.rate),
                "voice": a.voice,
                "rate": a.rate,
                "bytes": dest.stat().st_size
            }
            # Grava cada sucesso de forma atômica: a execução pode ser retomada.
            write_manifest(manifest_path, manifest)
        else:
            failures.append(key)
        if i < len(pending):
            time.sleep(a.delay)
    print(f"Gerados: {len(pending) - len(failures)} | falhas: {len(failures)}")
    if failures:
        print("Falhas: " + ", ".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nInterrompido. Os arquivos concluídos foram preservados.", file=sys.stderr)
        raise SystemExit(130)
