# Avaliação da POC de encoders

A POC recebida em `tcc_encoding_poc` é uma demonstração funcional para dois qubits, três encoders e três transformações intencionais. Sua implementação original permanece na pasta irmã do repositório, `../tcc_encoding_poc`, sem alterações nos arquivos-fonte. A avaliação abaixo foi realizada em 13/10/2026.

A proposta didática está correta nos exemplos usuais: inverter bits pode alterar um estado Basis; substituir RY por RX e descartar sinais em Amplitude podem preservar probabilidades em Z mesmo quando alteram o estado. O problema para usá-la como base experimental aparece nos contratos de entrada, na estabilidade numérica, na classificação de resultados inválidos e no registro das evidências.

## Execução reproduzida

Foi criado um ambiente isolado em `/tmp/tcc-poc-audit-env`, com Python 3.13.7, PennyLane 0.45.1, NumPy 2.5.4 e pytest 9.1.1. As dependências vieram do `requirements.txt` da POC. Nenhum pacote desse ambiente foi usado como justificativa para mudar as dependências do novo projeto.

Na pasta da POC, a execução foi:

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/tcc-poc-audit-env/bin/python -m pytest -q -p no:cacheprovider tests
```

Os 18 testes passaram. O experimento original, executado com saída em `/tmp/tcc-poc-audit-results.csv`, produziu 12 casos: a comparação de probabilidades detectou um dos três mutantes e a fidelidade detectou os três. Para Angle com `[0.5, 1.2]`, a fidelidade de RY contra RX foi `0.500644390384`.

Também foram gerados 512 vetores reais de quatro posições com `np.random.default_rng(1876).normal(size=(512, 4))`. A preparação Amplitude foi comparada com o vetor normalizado diretamente. O maior erro absoluto de amplitude foi `2.220446049250313e-16`. Isso sustenta o funcionamento da decomposição para esses casos comuns, mas não cobre todos os reais aceitos pela validação.

O comando `pytest -q` documentado no README não funcionou na invocação pelo executável desse ambiente: a coleta falhou com `ModuleNotFoundError: No module named 'encoders'`. A chamada `python -m pytest` funcionou porque incluiu a pasta atual na busca de módulos. Trata-se de uma fragilidade do empacotamento e da forma de executar a suíte, não de um defeito matemático dos encoders.

## Defeitos encontrados

Em Amplitude, a normalização faz `x / np.linalg.norm(x)` tanto na implementação quanto no oráculo. Para `[1e308, 1e308, 1e308, 1e308]`, a norma transborda. O encoder retornou `[1, 0, 0, 0]`, enquanto o oráculo retornou o vetor nulo. O estado correto seria a superposição uniforme. O circuito continuou produzindo um estado válido, mas a preparação estava incorreta e o oráculo também deixou de representar um estado válido.

No outro extremo, `[1e-300, 0, 0, 0]` passou pela validação, mas a norma tornou-se zero por underflow e o encoder produziu amplitudes `NaN`. Para `[1e-300, 1e-300, 1e-300, 1e-300]`, o encoder produziu a superposição uniforme, porém o oráculo produziu valores não finitos. Compartilhar a mesma normalização vulnerável reduz a independência numérica das duas verificações.

O experimento não valida a norma nem a finitude antes de comparar os resultados. Para reproduzir o efeito na classificação, apenas a variável `EXPERIMENTS` em memória foi substituída por um caso Amplitude com `[1e-300, 0, 0, 0]`; o código-fonte não foi editado. A saída em `/tmp/tcc-poc-audit-nonfinite.csv` registrou erro de probabilidade e fidelidade como `nan`, mas ambos os indicadores de detecção como `False`. Isso ocorre porque comparações como `nan > 1e-8` são falsas. O resumo foi `0/1`, transformando uma execução inválida em aparente sobrevivência do mutante.

A conversão `np.asarray(..., dtype=float)` ocorre antes de verificar se a entrada é real. Arrays NumPy complexos em Angle e Amplitude perderam a parte imaginária e geraram `ComplexWarning`, sem rejeição. Listas complexas podem resultar em exceção, criando comportamento diferente conforme a representação da mesma informação. Um contrato que aceita somente reais deve rejeitar o tipo complexo antes dessa conversão.

## O que foi aproveitado

Foram mantidos os três contratos didáticos principais: bits na base computacional, uma rotação RY por feature e amplitudes reais normalizadas. A preparação explícita por rotações, os oráculos matemáticos e a comparação insensível à fase global são pontos adequados para a qualificação.

A nova base separa preparação, observação e mutação. Os encoders devolvem circuitos componíveis, em vez de criar e executar um dispositivo internamente a cada chamada. O suporte passa a um até cinco qubits, com dois até 32 valores reais em Amplitude e preenchimento por zeros documentado.

A normalização foi estabilizada e o oráculo de Amplitude usa cálculo decimal independente. Os tipos são validados antes da conversão; estados não finitos ou sem norma unitária são rejeitados antes das comparações. A API de mutantes usa enums, constantes e um catálogo imutável, com testemunhas e explicação de quando a transformação não altera o estado. Controles equivalentes permanecem separados dos defeitos.

A mudança para Qiskit atende à organização escolhida para o TCC. Ela não implica que os erros de normalização, validação e classificação fossem defeitos do PennyLane. Eles estavam no código da POC e poderiam aparecer com qualquer biblioteca.

## Alcance das evidências

Passar nos testes originais e nos 512 vetores gerados não demonstrou correção em todo o domínio declarado. Os extremos numéricos forneceram contraexemplos. Da mesma forma, detectar os três mutantes originais com suas entradas selecionadas não demonstra eficácia geral de uma estratégia de teste.

A POC usa probabilidades extraídas do estado ideal, sem medição por shots. Chamar essa comparação de probabilística não significa que houve inferência estatística sobre amostras. A distinção precisa ser mantida no experimento do TCC.

As três transformações originais e as novas transformações do catálogo são sintéticas. Sua utilidade para explorar contratos e observabilidade não substitui evidência de representatividade de falhas reais. Os resultados desta auditoria qualificam os exemplos e identificam defeitos concretos da POC; não estabelecem uma lacuna científica.

O desenho da nova implementação está em [encoder-contracts.md](encoder-contracts.md). O uso das funções está no [README dos encoders](../src/qml_encoding/encoders/README.md). Os resultados de uma execução da nova qualificação devem ser consultados nas próprias evidências geradas, sem confundi-los com os números da auditoria acima.

## Identificação da versão avaliada

Os hashes SHA-256 dos arquivos originais, relativos à pasta `tcc_encoding_poc`, são:

```text
encoders.py
fd1846a41992201468c9b1e4ec087a86625ca60d0a9e72074f1d3185742b07a7

oracles.py
4e89aafbbe1309980a82ac03d07834c27ad5ecfd867616e8113b2b7b342733ee

experiment.py
f544096211badf19a424cd9545e7b3c772df2ff3aa83b542a33f14bf7733a27a

tests/test_encoders.py
74e98cd855966d90f34c34ec10599157042789ec6295e1cc6c6166c96a3ce590
```

O ambiente e os CSVs em `/tmp` são artefatos locais temporários. Este documento registra os achados e os arquivos avaliados; não pressupõe a disponibilidade permanente desses arquivos temporários em outro computador.
