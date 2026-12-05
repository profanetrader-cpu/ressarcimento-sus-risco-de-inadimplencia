# Glossário

Termos do domínio e do método usados nos documentos deste projeto. Existe porque um relatório que
exige do leitor conhecer a sigla antes de entender a frase perde o leitor na primeira página.

---

## Domínio — ressarcimento ao SUS

| Termo | O que é |
|---|---|
| **Ressarcimento ao SUS** | Obrigação legal de a operadora de plano de saúde reembolsar o poder público pelo atendimento que seu beneficiário recebeu na rede pública, quando o procedimento é coberto pelo plano |
| **GRU** — Guia de Recolhimento da União | O documento de cobrança. **Uma GRU consolida vários atendimentos**, e é a chave pela qual o valor cobrado deve ser deduplicado antes de qualquer soma |
| **Competência** | O período (mês ou ano) a que o atendimento se refere. Diferente da data de emissão da cobrança e da data de pagamento |
| **Dívida ativa** | Inscrição do débito não pago para cobrança judicial. É o estado terminal que este projeto usa como desfecho principal |
| **SCPJ** — suspensão da cobrança por decisão judicial | A cobrança existe mas está suspensa por liminar. **Não pagar por liminar não é insolvência**, e confundir os dois faria a métrica medir litigiosidade |
| **DIOPS** | Documento de Informações Periódicas das Operadoras — as demonstrações contábeis trimestrais que as operadoras entregam à ANS. É a fonte da receita usada no denominador da métrica |
| **IEP** — Índice de Efetivo Pagamento | Índice publicado pela ANS com o cobrado, o pago e o parcelado **acumulados** por operadora desde o início da série |
| **Modalidade** | Classificação da operadora — medicina de grupo, cooperativa médica, seguradora especializada, autogestão, filantropia. Estratificador relevante: o efeito medido não é uniforme entre elas |
| **ABI** | Aviso de Beneficiário Identificado — a etapa em que a ANS informa à operadora quais atendimentos serão cobrados |

## Método — e a distinção que mais se confunde

| Termo | O que é | O que **não** é |
|---|---|---|
| **Grão** | O nível de detalhe de uma tabela: o que **uma linha representa**. O grão da base bruta é a **linha de atendimento**; o do painel analítico é **operadora × ano** | Não é a unidade de análise, embora coincidam no painel |
| **Granularidade** | A propriedade — o quão fino ou grosso é o grão. Usa-se para comparar ("o DIOPS tem granularidade mais grossa que o ressarcimento") | Não é um nível específico |
| **Unidade de análise** | A entidade sobre a qual o **estudo** afirma algo: aqui, a **operadora-ano** | Não é o grão das tabelas de origem, que é mais fino |
| **Coorte** | O conjunto de unidades que entra na análise por um critério de entrada declarado, e é acompanhado dali em diante | |
| **Estimando** | A quantidade que se quer estimar. Dois recortes diferentes da mesma população podem ser **estimandos diferentes**, e não uma estimativa e sua correção | |
| **Razão observado/ruído** | A dispersão observada entre as células dividida pela dispersão que o próprio tamanho das células produziria por acaso. Responde "isto é sinal ou é o tamanho da amostra falando" | Não é valor-p |
| **η² (eta quadrado)** | A fração da variância do desfecho atribuível a um fator. Serve para pôr fatores concorrentes na mesma escala | |
