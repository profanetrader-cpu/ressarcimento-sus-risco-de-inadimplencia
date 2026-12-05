# ADR-008 — Teste de ambiente e identificação das execuções

**Status:** aceito · **Data:** 02/09/2026

## Contexto

A promessa central de reprodutibilidade deste projeto é *"roda na máquina de outra pessoa"*. Ela é
barata de escrever e cara de sustentar: um contêiner que funciona na máquina de quem o construiu não
prova nada, porque é justamente onde as dependências já estão resolvidas.

O ambiente já falhou de três formas diferentes durante a fase anterior — permissão de escrita no
volume montado, biblioteca fora do caminho depois de desligar o ponto de entrada da imagem, e perda
de acesso quando dois contêineres montaram a mesma pasta. **Nenhuma delas apareceria num teste feito
numa máquina só.**

## Decisão

Um **teste de ambiente executável, parametrizado, que grava relatório por execução** e é rodado em
cada máquina onde o projeto precisa funcionar.

### Parâmetros obrigatórios

`--titulo` e `--descricao`. Um relatório sem título e sem descrição é um arquivo que ninguém sabe
por que existe três semanas depois — e o custo de exigi-los é uma linha de comando mais longa.
`--maquina` é opcional: um **rótulo escolhido pelo operador** (por exemplo, "notebook pessoal"),
que permite distinguir máquinas **sem registrar nada que as identifique**.

### Identificador da execução: composto

```
20260902T014233.487Z__a3f10c9e
└──── instante UTC com milissegundos ────┘  └─ 8 dígitos de UUID v4 ─┘
```

**Por que não só o instante com milissegundos.** Ordena e é legível, mas **falha exatamente no caso
de uso**: máquinas diferentes têm relógios diferentes. Duas execuções simultâneas em máquinas
distintas podem colidir no mesmo milissegundo, e desvio de relógio faz a ordenação mentir quando os
relatórios são reunidos.

**Por que não só UUID.** Garante unicidade e **perde a ordenação**. Uma pasta de relatórios listada
por nome ficaria em ordem aleatória, e a pergunta mais frequente — "qual foi a última execução nesta
máquina?" — exigiria abrir os arquivos.

**Por que o composto.** O prefixo temporal dá ordenação e leitura humana; o sufixo aleatório garante
unicidade entre máquinas mesmo com relógios desalinhados. O instante é gravado em **UTC** com o
deslocamento local registrado como campo separado, para que a ordenação não dependa de fuso.

*(Considerado e descartado: UUID v7, que embute o tempo e resolveria os dois problemas de uma vez,
mas ainda não está na biblioteca padrão da versão de Python usada na imagem — e acrescentar
dependência para gerar identificador é desproporcional.)*

### O que o relatório registra — e o que não registra

**Registra:** identificador, título, descrição, rótulo da máquina, instante em UTC e deslocamento
local; sistema da imagem do contêiner, versão do núcleo (que é o do hospedeiro), arquitetura,
número de processadores, memória total; versões das bibliotecas dentro do contêiner; e, por etapa
do teste, o nome, o resultado, a duração em milissegundos e uma mensagem curta. *O sistema
operacional do hospedeiro, o motor de contêiner e o modo do SELinux, previstos na primeira redação,
não são registrados: o teste roda dentro do contêiner e não os enxerga — ficam no rótulo livre da
máquina.*

**Não registra, por decisão:** nome da máquina, nome de usuário, endereço de rede, variáveis de
ambiente, caminhos absolutos e conteúdo de qualquer dado analisado. O relatório é sobre **o
ambiente**, não sobre quem o usa. Os caminhos aparecem sempre relativos à raiz do projeto, e o
teste não lê nenhum arquivo de `dados/`.

Consequência assumida: o relatório sozinho não permite reconstruir em qual máquina física rodou —
e é exatamente esse o objetivo. O rótulo opcional cobre a necessidade legítima de distinguir
máquinas.

### Formato

Dois arquivos por execução, com o mesmo identificador: **JSON** para comparar execuções por
programa, e **Markdown** para leitura humana, em `relatorios/ambiente/`.

## Consequências

O relatório vira evidência publicável: "o ambiente foi testado em *n* máquinas, com os resultados
abaixo" é uma afirmação verificável, e não uma promessa. É também o insumo natural da seção de
desafios técnicos — defeitos que só aparecem executando de verdade em máquinas diferentes.

O custo é baixo e recorrente: rodar o teste é um comando, e cada máquina nova acrescenta um
relatório em vez de exigir uma investigação.
