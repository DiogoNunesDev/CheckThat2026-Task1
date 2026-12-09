# Dados

A tarefa parte de uma afirmação publicada numa rede social e pede o artigo científico a que ela se refere. As afirmações estão em inglês, alemão ou francês. Os artigos estão todos em inglês, numa coleção comum de 10 000 publicações.

Cada artigo tem um identificador (`pubkey`), título, resumo, autores com afiliações e revista. Cada afirmação tem o texto e o identificador do único artigo certo. Esse artigo existe sempre na coleção.

| Split | Inglês | Alemão | Francês | Total | Artigos distintos (EN / DE / FR) |
|---|---:|---:|---:|---:|---|
| Treino | 14 977 | 1 460 | 2 807 | 19 244 | 3 001 / 1 026 / 2 162 |
| Desenvolvimento | 3 905 | 386 | 702 | 4 993 | 800 / 300 / 500 |
| Teste | 6 076 | 876 | 1 220 | 8 172 | 1 074 / 645 / 826 |

Dentro de cada idioma, os três splits não partilham artigos. Em inglês há cerca de cinco afirmações por artigo. Em alemão e francês, a relação é próxima de uma afirmação por artigo. O inglês representa 78% das afirmações de desenvolvimento e 74% das de teste. A pontuação oficial dá o mesmo peso aos três idiomas.

O split de treino não entra nas experiências. Nenhum modelo foi afinado.

A limpeza é a mesma para afirmações e artigos. Normaliza o texto, tira etiquetas HTML conhecidas e mantém o texto de desigualdades como `p < 0,05`. Nas afirmações, tira URLs, emojis, hashtags e marcas de thread. As `@menções` saem do texto principal. Uma segunda versão guarda-as como palavras (`@TheLancet` fica `The Lancet`), para as experiências de metadados. A menção `@user` sai sempre.

Depois da limpeza, o artigo continua com os quatro campos separados. As experiências juntam esses campos quando precisam de título e resumo, de autores ou da revista.
