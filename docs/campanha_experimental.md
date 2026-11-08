# Campanha experimental reproduzível

Esta revisão implementa o protocolo do TCC para comparar três suítes completas
em simulação ideal. As decisões abaixo foram registradas antes da coleta final.
Resultados medidos pertencem aos artefatos de cada execução; testes automatizados
do software não são resultados de eficácia das suítes.

## Dez melhorias implementadas

| Melhoria | Implementação e evidência verificável |
| --- | --- |
| S1 na grade inteira | 69 casos declarados por classes: Basis/Angle n=1..4; Amplitude d=2,3,4,5,8,9,16. Basis n=1 tem apenas duas entradas lógicas. |
| Corpus de falhas por dimensão | 17 operadores de mutação, 15 semânticos e 2 rejeições indevidas; testemunha independente por estrato, provas de equivalência e de duplicidade, categoria explícita. |
| Executor comum | `campaign.py`: mesmos mutantes elegíveis e teto de chamadas para S1/S2/S3, sem parada após detecção, com registros por tentativa e por caso. |
| Piloto e congelamento | `campaign_calibration.py`: regra publicada de orçamento, margem numérica, timeout e quantidade de sementes; piloto e coleta final separados. |
| Resultados auditáveis | `campaign_report.py`: matriz, denominadores, modos de detecção, custos, variabilidade, controles, sobreviventes e inconclusivos derivados dos registros brutos. |
| Contrato estrutural comum | Saída deve ter exatamente `2**n` amplitudes em Basis/Angle e `2**ceil(log2(d))` em Amplitude; tipo, finitude, norma e unitariedade verificados antes da fidelidade. |
| Verificação dos julgadores | Casos independentes que devem passar e falhar, superposições, fases complexas, fase global, padding, limites numéricos e precondições. |
| Agenda de S3 | Relações, posições, pares e escalas desacoplados; cobertura testada no prefixo que cabe no orçamento. |
| Entradas estruturadas e aleatórias | S2 tem ciclo fixo de quatro classes, três estruturadas e uma uniforme; fluxos por encoder/dimensão, prefixos estáveis e entradas efetivas salvas. |
| Verificação do executor | Resultados sintéticos conhecidos testam contagem, detecções repetidas, exclusões, timeout, falha de infraestrutura, integridade e reconstrução da síntese. |

## Grade, entradas e relações

A grade principal contém 15 estratos, até quatro qubits. A implementação permite
até cinco qubits, mas esse máximo não pertence à comparação atual. A validação
exaustiva das 30 entradas lógicas de Basis n=1..4 é uma qualificação complementar,
não uma ampliação silenciosa de S1.

S1 tem 14 casos Basis, 20 Angle e 35 Amplitude. Sua ordem não consulta os mutantes
nem suas testemunhas. O orçamento é um teto: S1 termina ao esgotar sua lista e
não recebe repetições nem sorteios para consumir chamadas restantes. Reexecutá-la
em diferentes sementes fornece medições de tempo, sem novas observações
independentes de eficácia.

S2 usa `structured-strata-v1`, com 25% por classe em blocos de quatro:

| Encoder | Classe 1 | Classe 2 | Classe 3 | Classe 4 |
| --- | --- | --- | --- | --- |
| Basis | fronteira | um bit ativo | padrão assimétrico | bits equiprováveis |
| Angle | extremos ±π | esparso com ângulo notável | magnitudes ordenadas, sinais mistos | uniforme em [-π,π) |
| Amplitude | uma componente não nula | esparso com sinais mistos | magnitudes ordenadas, sinais mistos | uniforme em [-1,1) |

Os extremos fechados de Angle são fornecidos pela classe estruturada. Os casos
Amplitudes extremos de S1 e da qualificação não alteram o suporte do gerador S2.
Representações diferentes dos mesmos bits não contam como novos dados lógicos.

S3 intercala origens S1 e S2 dentro de cada estrato. Em cada volta, aplica uma
relação a cada origem; a segunda volta aplica a relação complementar. Os índices
de relação, posição e escala têm ciclos separados, definidos em
`materialize_plans`. Pares de sementes consecutivas invertem a relação mantendo
as posições, evitando vincular A2 apenas a posições ímpares, por exemplo. A escala
M1 alterna 0,5 e 2. M2 troca pares de componentes antes do padding. A cobertura
executada aparece no relatório e pode ser menor que a cobertura do plano inteiro.

Cada par aplicável de S3 custa duas chamadas novas. Não se reutiliza um estado
observado em outro par, suíte ou mutante. Não se inicia um par quando restam menos
de duas chamadas; uma exceção na primeira chamada consome uma tentativa, e o
executor prossegue se houver orçamento. Inaplicabilidade custa zero chamadas,
fica registrada e não conta como aprovação nem como relação exercitada.

## Corpus e elegibilidade

`mutation_qualification.py` não importa as suítes. Usa referências analíticas,
sondagens próprias e provas específicas para decidir elegibilidade por dimensão.
As testemunhas não são inseridas automaticamente em S1/S2/S3.

| Estado | Interpretação e tratamento |
| --- | --- |
| `eligible` | Há testemunha válida no domínio e na dimensão; entra no denominador das três suítes. |
| `equivalent` | Prova explícita de equivalência ao original no estrato; excluído, mas registrado. |
| `duplicate` | Prova de identidade com outro mutante elegível, identificado no registro; excluído para não contar duas vezes a mesma falha. |
| `unresolved` | Sondagens não demonstraram diferença nem equivalência; excluído com limitação explícita. |
| `invalid` | Erro de qualificação ou configuração; a campanha é interrompida. |

As famílias adicionais incluem omissão em outra posição, omissão de rotação,
conversão indevida de graus para radianos aplicada a entradas já em radianos,
preenchimento na extremidade errada,
descarte de componente e rejeição de entradas válidas. Isso aumenta a diversidade
do corpus, mas não demonstra que suas frequências representem falhas reais.
Mutantes de uma mesma família e de diferentes dimensões não são necessariamente
defeitos estatisticamente independentes.

## Decisão e custo

S1/S2 consultam referências analíticas independentes; S3 transforma o estado
observado inteiro, sem referência analítica. Todos usam fidelidade de estados
puros e aceitam diferenças de fase global. Uma fase relativa incorreta continua
detectável quando a propriedade a expõe.

O observador efetivo constrói `qiskit.quantum_info.Operator`, verifica
unitariedade e obtém a primeira coluna, equivalente à aplicação em `|0...0>`.
A comparação não exige igualdade de todo o operador com uma referência. A matriz
tem `4**n` elementos; os tempos incluem esse custo, e não devem ser apresentados
como tempos de um simulador otimizado de vetores de estado ou de hardware.

O tempo de cada tentativa inclui encoder, observação, julgamento e registros em
memória. Exclui geração, qualificação, gravação em disco e inicialização do
container. Esses custos excluídos não integram a comparação de tempo por suíte.
A ordem das suítes é rotacionada por semente, dimensão e variante.

O prazo usa `ITIMER_REAL` em processo principal POSIX. Código nativo pode atrasar
a entrega do sinal; portanto não é um isolamento rígido de processos. Essa
limitação deve ser considerada para outros encoders. Para esta campanha pequena,
o relatório informa todos os tempos e ocorrências de timeout.

Uma divergência semântica, uma saída inválida ou uma exceção durante a chamada do
encoder em entrada válida podem detectar um mutante. Erros de configuração,
referência ou infraestrutura interrompem a coleta. O catálogo restringe o que é
tratado como rejeição indevida durante sua qualificação independente.

Timeout sozinho não detecta o mutante, não o retira do denominador e não confirma
que ele sobreviveu. Uma detecção anterior ao timeout permanece válida, enquanto o
custo total fica incompleto. A síntese distingue as duas situações.

## Regra de calibração e congelamento

O piloto usa sementes 31001..31005, orçamento inicial 12, fidelidade `1e-10`, norma
`1e-12` e timeout de 10 segundos por tentativa. A qualificação usa suas sementes
próprias; os testes de desenvolvimento não são a coleta final.

1. Selecionar o menor teto em {8,12,16,24,32} cujos planos de S3, agregados sobre as
   sementes piloto, visitam todas as classes geradas e ambas as relações aplicáveis
   de cada estrato. Para Basis n=1, exigir B1 e os dois bits lógicos. Essa regra não
   consulta a detecção de mutantes. Não garante que cada semente isolada cubra tudo.
2. Manter a tolerância de fidelidade apenas se o maior erro dos controles for no
   máximo um décimo dela e o erro de norma for no máximo `1e-13`. Falta de margem
   interrompe o congelamento e exige investigação.
3. Planejar a quantidade de sementes com `ceil((s/0,025)**2)`, onde `s` é o maior
   desvio padrão amostral (`ddof=1`) do score de S2/S3 no piloto. Arredondar para múltiplo de
   quatro, com mínimo 24 e máximo 80. É uma regra logística de planejamento da
   variabilidade de entradas, não garantia de precisão nem análise de poder para
   generalizar a outros defeitos. O alvo se refere ao planejamento da média do
   score, não à diferença pareada nem a um intervalo de confiança. O teto atingido
   é explicitado.
4. Fixar o timeout no maior valor entre 10 segundos e vinte vezes a maior duração
   completa do piloto. A coleta final usa sementes consecutivas a partir de 71000.

O congelamento exige piloto sem tentativas incompletas e grava a configuração e
a justificativa. A execução final exige o
piloto original, confere seu hash, reconstrói a calibração e verifica que o código
do pacote, as versões das dependências e o ambiente registrado não mudaram.
Se o software mudar, deve ser realizado e identificado um
novo piloto. Pastas de execução existentes não são sobrescritas.

## Artefatos e interpretação

Cada pasta de execução contém configuração, manifesto, qualificação por dimensão,
planos de entradas, casos, chamadas, tentativas por variante, matriz de detecção,
síntese JSON e relatório Markdown. A síntese verifica hashes, cobertura esperada,
unicidade e consistência entre casos e contadores. Pode ser reconstruída dos
dados brutos pela mesma versão do programa, sem repetir os encoders.

O numerador conta cada mutante uma vez por encoder/dimensão/suíte/semente; vários
casos que detectam o mesmo mutante não aumentam o score. Os denominadores são
iguais entre suítes. As diferenças pareadas seguem `S2 − S3`. Medianas, quartis,
amplitudes e desvios padrão são descritivos; S1 não recebe uma interpretação de
variabilidade aleatória de eficácia. Controles são relatados separadamente.

A utilidade científica esperada é oferecer contratos explícitos, uma comparação
reproduzível e exemplos de falhas que cada conjunto de propriedades deixa passar.
Isso ainda requer discussão com a literatura e revisão do autor. O corpus
sintético, uma implementação por encoder, tamanhos pequenos, simulação ideal e
seleção das relações delimitam qualquer conclusão. Não se pretende provar uma
superioridade universal nem eficácia no treinamento completo de modelos QML.

M1/M2, por exemplo, são compatíveis com um encoder que elimina sinais em
Amplitude. A sobrevivência desse mutante é uma limitação esperada das relações,
não motivo para acrescentar o oráculo analítico a S3 após observar os resultados.
