# Mandarim · HSK 5

Jogo estático (Vue 2.7 / Vuetify 2), sem servidor de aplicação. O HTML contém
as 1.300 palavras, os exemplos e as bibliotecas locais.

## Executar e publicar

1. Coloque index.html, sw.js, manifest.webmanifest, icon-192.png e icon-512.png na raiz do repositório.
2. Para testar localmente no Linux, nessa pasta execute:
   `python3 -m http.server 8000` e abra http://localhost:8000.
3. Para usar o GitHub Pages, publique a raiz do repositório. O jogo usa caminhos relativos.
4. Coloque o CSV real na raiz como `palavras_aprendidas.csv`, com cabeçalho `hanzi`, uma palavra por linha (a classificação não depende da ordem das linhas).
   Acontece uma tentativa de importação automática na primeira abertura via HTTP(S).
   Também é possível importar ou atualizar manualmente em Configurações.
5. Gere os áudios usando os scripts já fornecidos, ao lado de frases_hsk5_com_hsk4.json.
   Copie a pasta audio/ para a raiz: audio/palavras/hsk5-0001.mp3 e audio/frases/hsk5-0001.mp3.
   Verifique a permissão de redistribuição do serviço de voz antes de publicar.

O jogo também abre diretamente pelo HTML; IndexedDB e PWA são mais confiáveis
via HTTPS ou localhost. Os arquivos auxiliares são necessários para instalação e offline.

## Regras

- 30 minutos/dia, 7 introduções de segunda a sábado, de 1º de janeiro a 30 de setembro de 2027.
- A ordem de introdução é pseudoaleatória dentro dos dois grupos (conhecidas no CSV e inicialmente desconhecidas). O sorteio é feito a partir de uma semente individual, salva no IndexedDB e no backup JSON, de modo que a ordem permaneça estável ao recarregar a página. Palavras já introduzidas ficam fora das filas de introdução.
- A proporção automática é calculada a partir do CSV. São feitas revisões pendentes antes de novas introduções.
- Na introdução de cada palavra, a pista é sempre o hanzi (Hanzi → significado ou Hanzi → pronúncia). Caso ambos os modos estejam desmarcados, será usado Hanzi → significado. Nas revisões, todas as modalidades de palavras habilitadas podem ser sorteadas.
- Repetição espaçada por palavra: 1, 2, 4, 7, 16, 30, 30 e 30 dias entre acertos (D1/D3/D7/D14/D30/D60/D90/D120 no caso ideal).
- Resposta com ajuda é registrada, mas não avança o ciclo. Uma falha permite uma repetição adicional no mesmo dia.
- Exercícios de frases têm histórico independente e incluem somente palavras já introduzidas; importar uma palavra no CSV não basta. Critérios adicionais podem restringir a seleção. O filtro padrão inclui todas as introduzidas.
- O modal do modo teste indica o tamanho de cada universo, quantas palavras são elegíveis e quantos cartões serão sorteados. Se não houver palavras elegíveis, mostra a razão no próprio modal e oferece a configuração padrão (todas as 1.300 palavras, Hanzi → significado). Modalidades de frases sem palavras elegíveis ficam indisponíveis.
- O modo teste (inclusive seleção manual de palavras) mantém apenas o placar da sessão: nenhuma avaliação do teste é gravada nem modifica a pontuação acumulada, as introduções ou o agendamento de revisões. O cronômetro fica desativado no modo teste: o tempo não entra na meta diária nem no calendário. O teste pode ser realizado mesmo depois de atingir a meta. Os tempos gravados por versões anteriores permanecem, pois não distinguem modalidades de sessão. Avaliações anteriormente gravadas por versões antigas permanecem no histórico.
- Os estágios do sumário são exclusivos e contabilizam palavras, não cartões.
- Backup JSON permite mesclar por identificador de tentativa e sessão, ou substituir.
- Persistência no IndexedDB é local à origem do navegador. Faça backups periódicos.

## Frases

As 1.300 frases originais estão incluídas. Há tradução e pinyin completos para
28 exemplos. As demais têm pinyin segmentado automático e glossário, que devem
ser conferidos (especialmente caracteres polifônicos).
A tradução externa só é exibida como opção depois da revelação.
Em Configurações, exporte e preencha o CSV de complementos com colunas
`id,frase_pinyin,frase_portugues` e reimporte. A associação é por ID.
O código não inventa traduções integrais para exemplos que ainda não foram revisados.

## Fonte do vocabulário

Lista HSK Vocabulary Dataset (marpalo / Chinese Typing Practice), CC BY 4.0:
https://github.com/marpalo/hsk-vocabulary-dataset
https://creativecommons.org/licenses/by/4.0/
Traduções das palavras, categorias, exemplos e código preparados para este projeto.
