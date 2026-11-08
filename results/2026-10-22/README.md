# Avaliação da campanha de 22/10/2026

As dez melhorias estão implementadas e foram verificadas em uma campanha com
parâmetros congelados após um piloto separado. O sistema agora produz evidências
para as quatro perguntas experimentais do TCC. Isso melhora a adequação do
instrumento de pesquisa; não demonstra, por si só, novidade científica ou
generalização para aplicações QML completas.

## O que foi executado

- 702 testes automatizados aprovados; análise estática, formatação e construção
  dos pacotes de distribuição aprovadas.
- Qualificação anterior ampliada: 545/545 casos aprovados.
- Contratos complementares: 49 entradas inválidas rejeitadas com a exceção exata
  esperada e 15 entradas válidas aceitas com estado correto.
- Piloto: cinco sementes, 1.560 tentativas, 450 controles, sem falso positivo ou
  timeout. Configuração inicial: teto de 12 chamadas.
- Coleta final: 80 sementes novas, 15 estratos, teto comum de 16 chamadas por
  suíte/variante/estrato/semente; 24.960 tentativas e 305.327 chamadas de encoder.
- Controles finais: 7.200 tentativas, nenhum falso positivo ou resultado
  incompleto. Não houve timeout na coleta final.

Uma **tentativa** é a execução de uma suíte contra uma variante, em um estrato e
uma semente. Não é um caso individual nem uma falha independente. O corpus contém
17 operadores sintéticos. Das 86 combinações operador/dimensão, 74 foram
elegíveis, 11 tiveram equivalência ao original comprovada e uma foi excluída por
duplicidade comprovada. Os denominadores são iguais entre suítes em cada estrato.

O código executado corresponde a `7720991c9be566bb10ec88839cb119ef2da54fcf`;
a configuração final foi registrada antes da coleta no commit `59fe797`.
Python 3.13.17, Qiskit 2.5.2, NumPy 2.5.4 e SciPy 1.18.1 foram usados em Linux
aarch64 dentro do Docker. Os manifestos preservam versões, fontes e hashes.

## Resultados observados

S1 e S2 detectaram todos os mutantes elegíveis em todas as configurações e
sementes desta coleta. S3 também detectou todos em Basis e Angle. Em Amplitude,
o resultado dependeu da dimensão e, em alguns estratos, da semente.

| Amplitude d | Elegíveis | S1 | S2 | S3, mediana | S3, mínimo–máximo | S3, IQR |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 3 | 100% | 100% | 66,67% | 66,67%–66,67% | 0 |
| 3 | 6 | 100% | 100% | 83,33% | 83,33%–83,33% | 0 |
| 4 | 4 | 100% | 100% | 75% | 50%–75% | 0 |
| 5 | 6 | 100% | 100% | 83,33% | 50%–83,33% | 0 |
| 8 | 4 | 100% | 100% | 75% | 25%–75% | 25 p.p. |
| 9 | 6 | 100% | 100% | 83,33% | 50%–83,33% | 33,33 p.p. |
| 16 | 4 | 100% | 100% | 37,5% | 0%–75% | 25 p.p. |

Medianas e quartis são calculados sobre as 80 sementes. Com número par de
observações, uma mediana como 37,5% pode ficar entre dois scores efetivamente
observados. A [tabela completa por estrato](report.md) e os registros brutos
permitem examinar esses valores sem arredondamento.

O mutante `amplitude_absolute_values` sobreviveu a S3 nas 80 sementes de cada uma
das sete dimensões. Esse resultado está de acordo com a dedução do protocolo:
retirar os sinais preserva a invariância por escala positiva e a compatibilidade
com permutação, embora viole o contrato de Amplitude. Há uma limitação estrutural
dessas relações; aumentar somente o número de sorteios não a resolve.

Os outros sobreviventes de S3 foram omissão da rotação raiz, descarte da última
componente e inversão da ordem dos qubits, em algumas dimensões e sementes.
As contagens de sobrevivência foram, respectivamente, 90, 107 e 6, somando
dimensões e sementes. São observações repetidas dos mesmos operadores, não
novas falhas independentes. Não atribuímos automaticamente a mesma causa a
todos os sobreviventes: entradas, pares selecionados e orçamento precisam ser
considerados ao examinar cada registro.

| Suíte | Tentativas sobre mutantes | Chamadas efetivas | Soma dos tempos das tentativas |
| --- | ---: | ---: | ---: |
| S1 | 5.920 | 28.640 | 24,742 s |
| S2 | 5.920 | 94.720 | 76,118 s |
| S3 | 5.920 | 94.127 | 69,685 s |

Essa tabela exclui controles. Os tempos incluem construção do circuito,
observação via `Operator`, julgamento e registro em memória. Excluem geração,
qualificação, gravação em disco e inicialização do container. Não são tempos de
hardware quântico nem tempos totais de ponta a ponta. S1 consumiu menos chamadas
porque esgotou sua lista fixa: seu menor tempo não permite afirmar um custo
intrínseco menor por teste ou uma superioridade geral.

## Relação com a proposta do TCC

| Pergunta | Evidência agora disponível | Limite da conclusão |
| --- | --- | --- |
| Qual proporção de falhas é detectada? | Scores com denominadores qualificados por dimensão e mesmo teto de chamadas. | O score descreve este corpus sintético e estas configurações. |
| Quais falhas são percebidas ou escapam? | Matriz por mutante, dimensão, categoria e semente; modos semântico e por exceção separados. | Categorias escolhidas não estimam a frequência de falhas reais. |
| Qual o custo e a variação? | Chamadas, primeira detecção, tempos completos, diferenças pareadas e distribuição por semente. | S1 fixa não fornece repetições independentes de eficácia; tempo depende do ambiente e do observador. |
| Há reprovações indevidas? | Controles e referência executados nas mesmas condições antes dos mutantes; nenhum falso positivo observado. | Ausência observada não prova ausência em todo o domínio; controles não são uma amostra IID de programas. |

S1/S2 usam referências analíticas completas e compartilham infraestrutura. O
empate em 100% indica um efeito de teto neste catálogo; não estabelece que as
estratégias sejam equivalentes em geral. S3 combina outro julgamento com outras
origens e transformações. Portanto, a diferença entre suítes não identifica o
efeito causal isolado de geração aleatória ou teste metamórfico.

A regra de planejamento sugeriu 89 sementes e encontrou o teto logístico
pré-estabelecido de 80. O alvo de erro-padrão de 2,5 pontos percentuais referia-se
ao planejamento da média dos scores, não a uma garantia ou ao contraste pareado.
Nenhum intervalo de confiança ou valor-p é apresentado. As 80 sementes não
ampliam a diversidade de operadores de mutação.

A contribuição defensável é o **artefato reproduzível**, com contratos explícitos,
falhas qualificadas e exemplos verificáveis dos limites dos julgamentos usados.
O estudo cobre uma implementação por encoder, dados sintéticos, poucos qubits e
simulação ideal. Não avalia treino, acurácia QML, ruído ou escalabilidade. A
originalidade em relação à literatura ainda precisa ser argumentada com fontes
verificadas; o número de testes aprovados não estabelece essa originalidade.

As verificações complementares de contrato qualificam a implementação de
referência. Não constituem uma campanha de mutantes que aceitam entradas
proibidas. O corpus separado de aceitação indevida mencionado no protocolo
continua distinto da campanha principal aqui executada; não se devem atribuir
resultados a ele a partir das 49 rejeições corretas.

## Evidências e reprodução

O [registro de validação](validation.json) resume os comandos aprovados e as
contagens. `evidence.tar.gz` preserva as pastas completas do piloto, da coleta
final e da qualificação, além das verificações complementares. Seus hashes
estão em `checksums.json`.

Use as fontes da revisão indicada acima; o argumento `SOURCE_COMMIT` apenas
registra a revisão e não troca o código do checkout. Nesta entrega, os commits
posteriores a ela alteram somente configurações, documentação e evidências.
Na raiz do repositório, extraia em uma pasta nova:

```sh
mkdir -p experiments/replay-20261022
tar -xzf results/2026-10-22/evidence.tar.gz -C experiments/replay-20261022
docker compose build --build-arg SOURCE_COMMIT=7720991c9be566bb10ec88839cb119ef2da54fcf
docker compose run --rm app run-campaign --summarize \
  --output experiments/replay-20261022/final-20261022
```

A síntese foi reconstruída sem repetir os encoders e produziu o mesmo hash de
`summary.json`. Ela verifica integridade, cobertura, contadores e denominadores.
Para uma nova execução dos encoders, use o fluxo piloto → calibração → final do
[README principal](../../README.md), com pastas e configuração local novas. Tempos
e hashes que incluem horários naturalmente mudarão entre execuções.

O [protocolo operacional](../../docs/campanha_experimental.md) descreve as dez
melhorias e as regras. A redação da monografia deve incorporar o uso de `Operator`,
a grade de S1, a mistura de S2, a agenda de S3, as regras de elegibilidade e
calibração, estes resultados e suas limitações. Este documento é uma análise de
apoio ao autor, não substitui a discussão acadêmica da monografia.
