# Encoders do TCC

Esta pasta contém Basis, Angle e Amplitude. Cada função recebe um vetor clássico e devolve um circuito Qiskit que prepara sua representação quântica. O circuito começa com todos os qubits em zero e não inclui medição nem reset. Ele pode ser inspecionado, simulado ou usado no início de um circuito maior.

Em Basis e Angle, o valor de índice `i` corresponde ao qubit `q(n-1-i)`, onde `n` é o número de qubits. Assim, o primeiro valor ocupa o fator mais à esquerda do estado `|q(n-1) ... q1 q0>`, na ordem nativa do Qiskit. Em Amplitude, cada valor determina a amplitude de um estado da base: com dois qubits, as posições seguem `00`, `01`, `10` e `11`. A entrada Basis `[1, 0]` aplica X em q1 e representa `|10>`. Tanto `Statevector.from_instruction` quanto `logical_statevector` devolvem as amplitudes nessa ordem.

## O que cada um faz

Basis recebe de um a cinco bits. Aplica X nos qubits associados aos bits 1 e mantém os demais em zero. Para `[1, 0]`, o estado esperado é `[0, 0, 1, 0]`, na ordem `00`, `01`, `10`, `11`. O resultado `10` tem probabilidade 1 em Z no modelo ideal e aparece como `10` nas contagens nativas do Qiskit quando cada qubit é medido no bit clássico de mesma posição.

Angle recebe de um a cinco números reais finitos, em radianos. O valor de índice `i` determina uma rotação RY em `q(n-1-i)`. Não há conversão de graus, escala automática ou normalização dos ângulos. Para um único valor `theta`, as amplitudes são `cos(theta / 2)` e `sin(theta / 2)`. Assim, `angle_encode([0.0])` prepara `|0>` e `angle_encode([math.pi])` prepara `|1>`, dentro da precisão numérica.

Amplitude recebe de dois a 32 números reais finitos, com pelo menos um valor diferente de zero. Normaliza o vetor e, quando necessário, acrescenta zeros ao final até a próxima potência de dois. Por exemplo, `[1, 2, 3]` usa dois qubits e prepara `[1, 2, 3, 0] / sqrt(14)`. Os sinais são preservados. `[1, 1, 1, 1]` produz quatro amplitudes iguais a 0,5 e quatro probabilidades iguais a 0,25 em Z. A preparação usa uma árvore explícita de rotações RY controladas; não chama um template pronto de amplitude.

Os três encoders preservam o vetor recebido. Entradas com dimensão incorreta, valores não finitos ou tipos incompatíveis são rejeitadas. Amplitude não aceita valores complexos nesta versão.

## Como usar

Execute os comandos na raiz do repositório. O ambiente qualificado usa Python 3.13, Qiskit 2.5.2 e NumPy 2.5.4. As versões resolvidas estão em `uv.lock`.

É necessário ter o [uv instalado](https://docs.astral.sh/uv/getting-started/installation/). Ele cria o ambiente isolado e pode obter a versão do Python indicada em `.python-version`.

```sh
uv sync --frozen
```

Depois, em uma sessão Python iniciada com `uv run python`:

```python
from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.observations import logical_statevector

basis_circuit = basis_encode([1, 0])
angle_circuit = angle_encode([0.5, 1.2])
amplitude_circuit = amplitude_encode([-1.0, 1.0, 1.0, 1.0])

print(basis_circuit.draw())
print(logical_statevector(basis_circuit))
print(logical_statevector(angle_circuit))
print(logical_statevector(amplitude_circuit))
```

O primeiro estado será aproximadamente `[0, 0, 1, 0]`. O último será equivalente a `[-0.5, 0.5, 0.5, 0.5]`. Uma mudança de fase global, como trocar o sinal de todas as amplitudes, representa o mesmo estado físico neste contrato.

## Como usar os mutantes

Os identificadores estão centralizados em [mutations.py](../mutations.py). Use os enums para selecionar o encoder e a transformação. Não passe nomes de erros como strings soltas.

```python
from qml_encoding.mutations import EncoderKind, MutationId, build_mutant
from qml_encoding.observations import fidelity, logical_statevector
from qml_encoding.oracles import expected_angle

values = [0.5, 1.2]
mutant = build_mutant(
    EncoderKind.ANGLE,
    values,
    MutationId.ANGLE_REPLACE_RY_WITH_RX,
)

print(fidelity(expected_angle(values), logical_statevector(mutant)))
```

A fidelidade será aproximadamente 0,500644. Nesse exemplo, a troca de RY por RX muda o estado, embora preserve as probabilidades em Z. O catálogo registra o contrato violado, uma entrada que revela a diferença e uma entrada que não a revela. Há também três controles equivalentes, identificados por `ControlId`, para verificar se a comparação respeita equivalência física.

## Como verificar

```sh
uv run pytest
uv run ruff check .
uv run mypy
uv build
uv run qualify-encoders --output experiments/encoder-qualification/my-run
```

A qualificação confronta os circuitos com referências matemáticas independentes e cria `qualification.json`, com os dados detalhados e o resultado no campo `summary`, `qualification.csv`, com o resumo por caso, e `manifest.json`, com a indicação de gravação concluída e os hashes dos resultados. `complete` no manifesto não significa que a qualificação passou. A pasta de saída deve ser nova; uma execução anterior não é sobrescrita. O comando termina com código 1 quando a qualificação falha.

Para validar o circuito antes de obter seu estado, `logical_statevector` constrói o operador completo, com `4^n` elementos, em vez de manter apenas as `2^n` amplitudes do estado. Esse custo fica limitado a cinco qubits. O helper recusa bits clássicos e operações não unitárias. As probabilidades calculadas aqui são exatas no simulador, sujeitas apenas à precisão numérica. Elas não são frequências obtidas por shots.

Os contratos, as condições de uso e a interpretação dos defeitos estão em [encoder-contracts.md](../../../docs/encoder-contracts.md). A análise da implementação recebida inicialmente está em [encoder-poc-review.md](../../../docs/encoder-poc-review.md).
