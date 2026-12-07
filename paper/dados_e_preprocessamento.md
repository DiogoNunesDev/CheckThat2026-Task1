# Dados e pré-processamento

Tarefa: dada uma afirmação publicada numa rede social, encontrar o artigo científico a que ela se refere, dentro de uma coleção de 10 000 publicações.

## O que há em cada ficheiro

A coleção é uma só e serve para todos os idiomas. As afirmações estão em inglês, alemão e francês. Os artigos estão em inglês.

`collection_data.json` tem 10 000 publicações. Cada uma tem um `pubkey` único e quatro campos de texto: `title`, `abstract`, `venue` e `authors`. Nenhum campo está vazio. O campo `authors` junta o nome e a afiliação no mesmo texto.

As afirmações têm `index`, `text` e `pubkey`. O `pubkey` é o artigo certo. Todas as afirmações, incluindo as de teste, apontam para um artigo que existe na coleção.

| Ficheiro | Idioma | Split | Afirmações | Artigos distintos |
|---|---|---|---:|---:|
| en_train.json | inglês | train | 14 977 | 3 001 |
| en_dev.json | inglês | dev | 3 905 | 800 |
| final_en_test.json | inglês | test | 6 076 | 1 074 |
| de_train.json | alemão | train | 1 460 | 1 026 |
| de_dev.json | alemão | dev | 386 | 300 |
| final_de_test.json | alemão | test | 876 | 645 |
| fr_train.json | francês | train | 2 807 | 2 162 |
| fr_dev.json | francês | dev | 702 | 500 |
| final_fr_test.json | francês | test | 1 220 | 826 |

Em inglês há várias afirmações para o mesmo artigo (cerca de 5 por publicação no train). Em alemão e francês a relação é mais próxima de uma afirmação por artigo.

Dentro de cada idioma, train, dev e test não partilham artigos. O `index` repete-se entre splits, por isso cada afirmação fica identificada por `language_split_index`, por exemplo `en_train_0`.

## Ruído encontrado

Nas afirmações, o ruído é típico das redes sociais:

- 38,5% têm `@menções`
- 24,3% têm `#hashtags`
- 11,6% têm emojis
- 0,7% têm marcas de thread, como `1/n` ou `26/n`

Não há URLs nas afirmações. Nos artigos, o problema mais comum é HTML no título (2,6%) e no resumo (3,9%), por exemplo `<i>N,N</i>` ou `<scp>COVID</scp>`.

## O que a limpeza faz

A função `clean_text` aplica a mesma limpeza às afirmações e aos artigos:

1. Converte entidades HTML e normaliza o Unicode.
2. Converte as variantes de hífen e os travessões (`‐`, `‑`, `–`, `—`, `−`) num hífen normal (`COVID‑19` fica `COVID-19`).
3. Tira etiquetas HTML conhecidas (`<i>N,N</i>` fica `N,N`; `CO<sub>2</sub>` fica `CO2`). Só saem as etiquetas HTML de uma lista fechada (`i`, `sub`, `scp`, …) e as etiquetas XML com prefixo (`jats:p`, `mml:math`): desigualdades como `p < 0.05 … n > 100` ficam no texto.
4. Tira URLs e `@menções`. Uma segunda versão de cada afirmação (`text_mentions`) mantém a menção como palavras (`@TheLancet` fica `The Lancet`, `@Karl_Lauterbach` fica `Karl Lauterbach`), para as experiências B1m–B4m. A menção anonimizada `@user` sai nas duas versões.
5. Tira o `#` e fica a palavra (`#COVID19` fica `COVID19`).
6. Tira marcas de thread (`1/n Fresh study` fica `Fresh study`).
7. Tira emojis e espaços a mais.
8. Volta a juntar um hífen partido por HTML (`COVID -19` fica `COVID-19`).

A limpeza não passa o texto a minúsculas, não tira stopwords e não faz stemming. Isso fica para o BM25. O texto limpo é o mesmo que os embeddings vão usar. Título, resumo, revista e autores ficam em campos separados em `colecao.json`. A função `join_article` junta esses campos em duas representações com o mesmo `pubkey`: a base é `title + abstract`; a enriquecida é `title + abstract + authors + venue`.

## Ficheiros produzidos

A limpeza grava quatro ficheiros em `data/processed`:

- `colecao.json`: 10 000 artigos, com `pubkey`, `title`, `abstract`, `venue` e `authors`.
- `colecao_base.json`: os mesmos 10 000 `pubkey`, com `text` igual a `title + abstract`.
- `colecao_enriquecida.json`: os mesmos 10 000 `pubkey`, na mesma ordem, com `text` igual a `title + abstract + authors + venue`.
- `afirmacoes.json`: 32 409 afirmações, com `id`, `index`, `language`, `split`, `pubkey`, `text` e `text_mentions`.

Nenhuma afirmação ficou vazia. O texto mudou em 23 502 afirmações. Nos artigos, o título mudou em 1 278 casos e o resumo em 3 055. A causa mais comum são os hífens especiais e os travessões (1 054 títulos e 2 121 resumos); seguem-se as etiquetas HTML (260 títulos e 331 resumos) e as entidades HTML (41 títulos e 608 resumos). Um campo pode ter mais do que uma causa.

A primeira versão da limpeza tirava tudo o que estava entre `<` e `>`, o que também apagava texto verdadeiro: tudo o que ficava entre um `<` de uma desigualdade, como `p < 0.05`, e o `>` seguinte, às vezes a maior parte do resumo. Eram 283 trechos, com 89 528 caracteres, em 168 resumos. O artigo certo de 1,3% das afirmações inglesas do dev e de 2,4% das do teste estava entre esses resumos. Todas as experiências foram corridas de novo com a limpeza corrigida.
