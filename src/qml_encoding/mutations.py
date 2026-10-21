"""Mutantes sintéticos e controles equivalentes dos encoders."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType

from qiskit import QuantumCircuit
from qiskit.circuit import Gate
from qiskit.circuit.library import RYGate, XGate

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.encoders.validation import (
    NumericVector,
    validate_amplitude_input,
    validate_angle_input,
    validate_basis_input,
)

FIRST_ANGLE_SCALE_FACTOR = 2.0
FIRST_ANGLE_OFFSET_RADIANS = 0.05
FULL_TURN_RADIANS = 2.0 * math.pi

Witness = tuple[int | float, ...]


class EncoderKind(StrEnum):
    """Identifica o contrato do encoder usado no experimento."""

    BASIS = "basis"
    ANGLE = "angle"
    AMPLITUDE = "amplitude"


class MutationId(StrEnum):
    """Identifica cada transformação defeituosa de forma estável."""

    BASIS_REVERSE_FEATURES = "basis_reverse_features"
    BASIS_OMIT_FIRST_X = "basis_omit_first_x"
    ANGLE_REPLACE_RY_WITH_RX = "angle_replace_ry_with_rx"
    ANGLE_NEGATE_ANGLES = "angle_negate_angles"
    ANGLE_REVERSE_FEATURES = "angle_reverse_features"
    ANGLE_SCALE_FIRST_ANGLE = "angle_scale_first_angle"
    ANGLE_OFFSET_FIRST_ANGLE = "angle_offset_first_angle"
    AMPLITUDE_ABSOLUTE_VALUES = "amplitude_absolute_values"
    AMPLITUDE_REVERSE_QUBIT_ORDER = "amplitude_reverse_qubit_order"
    AMPLITUDE_OMIT_ROOT_ROTATION = "amplitude_omit_root_rotation"


class EvidenceOrigin(StrEnum):
    """Informa a origem da transformação, sem atribuí-la a um defeito real."""

    SYNTHETIC = "synthetic"


class ControlId(StrEnum):
    """Identifica transformações que devem preservar o estado físico."""

    BASIS_DOUBLE_X = "basis_double_x"
    ANGLE_FULL_TURN = "angle_full_turn"
    AMPLITUDE_GLOBAL_SIGN = "amplitude_global_sign"


@dataclass(frozen=True, slots=True)
class MutationSpec:
    """Descreve um defeito intencional e as entradas usadas para qualificá-lo.

    Atributos:
        id: Identificador estável usado para selecionar e registrar a transformação.
        encoder: Contrato do encoder ao qual a transformação pertence.
        description: Explicação da transformação feita no código.
        violated_contract: Requisito cuja violação deve ser revelada por uma entrada adequada.
        witness: Entrada que deve produzir um estado diferente do previsto pelo contrato.
        unchanged_input: Exemplo opcional que preserva o estado físico; não prova equivalência
            em todo o domínio de entradas.
        activation: Descrição das condições de ativação, sem executar uma verificação.
        interpretation: Explicação de quando o defeito pode ficar oculto ou não produzir efeito.
        origin: Origem da evidência; sintética significa que o defeito foi criado para o estudo.
    """

    id: MutationId
    encoder: EncoderKind
    description: str
    violated_contract: str
    witness: Witness
    unchanged_input: Witness | None
    activation: str
    interpretation: str
    origin: EvidenceOrigin = EvidenceOrigin.SYNTHETIC


@dataclass(frozen=True, slots=True)
class ControlSpec:
    """Descreve um controle que preserva o estado e fica fora da pontuação de mutação.

    Atributos:
        id: Identificador estável usado para selecionar e registrar o controle.
        encoder: Contrato do encoder sob o qual se espera equivalência de estados.
        witness: Entrada representativa verificada na qualificação, sem constituir prova geral.
        description: Explicação da transformação equivalente.
        proof: Argumento textual de equivalência, não um certificado verificado automaticamente.
    """

    id: ControlId
    encoder: EncoderKind
    witness: Witness
    description: str
    proof: str


MUTATION_CATALOG: Mapping[MutationId, MutationSpec] = MappingProxyType(
    {
        specification.id: specification
        for specification in (
            MutationSpec(
                id=MutationId.BASIS_REVERSE_FEATURES,
                encoder=EncoderKind.BASIS,
                description="Inverte a ordem dos bits antes de preparar o circuito.",
                violated_contract="O bit de posição i deve ser associado ao qubit n - 1 - i.",
                witness=(1, 0),
                unchanged_input=(1, 1),
                activation="O vetor de bits precisa ser diferente de sua inversão.",
                interpretation="Uma entrada simétrica não distingue a troca de posições.",
            ),
            MutationSpec(
                id=MutationId.BASIS_OMIT_FIRST_X,
                encoder=EncoderKind.BASIS,
                description="Omite a porta X destinada ao primeiro bit, no qubit n - 1.",
                violated_contract="Um bit 1 na primeira posição deve preparar o qubit n - 1 em 1.",
                witness=(1, 0),
                unchanged_input=(0, 1),
                activation="O primeiro bit deve ser 1 para existir uma porta a omitir.",
                interpretation="A omissão é inativa quando o primeiro bit já é zero.",
            ),
            MutationSpec(
                id=MutationId.ANGLE_REPLACE_RY_WITH_RX,
                encoder=EncoderKind.ANGLE,
                description="Substitui todas as rotações RY por RX.",
                violated_contract="Cada valor deve determinar uma rotação no eixo Y.",
                witness=(0.5, 1.2),
                unchanged_input=(0.0, 0.0),
                activation="Ao menos um ângulo deve produzir estados distintos em RX e RY.",
                interpretation="Na base Z as probabilidades coincidem a partir do estado zero.",
            ),
            MutationSpec(
                id=MutationId.ANGLE_NEGATE_ANGLES,
                encoder=EncoderKind.ANGLE,
                description="Troca o sinal de todos os ângulos.",
                violated_contract="O sentido da rotação deve respeitar o sinal da entrada.",
                witness=(0.5, 1.2),
                unchanged_input=(0.0, 0.0),
                activation="Os ângulos devem alterar o estado além de uma fase global.",
                interpretation="A base Z não revela a troca de sinal das amplitudes reais.",
            ),
            MutationSpec(
                id=MutationId.ANGLE_REVERSE_FEATURES,
                encoder=EncoderKind.ANGLE,
                description="Inverte a associação dos ângulos aos qubits.",
                violated_contract="O ângulo de posição i deve controlar o qubit n - 1 - i.",
                witness=(0.5, 1.2),
                unchanged_input=(0.5, 0.5),
                activation="As posições trocadas devem produzir estados físicos diferentes.",
                interpretation="Ângulos iguais ou equivalentes podem ocultar a troca.",
            ),
            MutationSpec(
                id=MutationId.ANGLE_SCALE_FIRST_ANGLE,
                encoder=EncoderKind.ANGLE,
                description="Multiplica o primeiro ângulo pelo fator de escala definido.",
                violated_contract="O ângulo deve ser usado em radianos sem escala adicional.",
                witness=(0.5, 1.2),
                unchanged_input=(0.0, 1.2),
                activation="A escala deve gerar uma rotação finita e fisicamente diferente.",
                interpretation="Zero não ativa a escala; overflow é rejeitado, sem ocultação.",
            ),
            MutationSpec(
                id=MutationId.ANGLE_OFFSET_FIRST_ANGLE,
                encoder=EncoderKind.ANGLE,
                description="Soma o deslocamento definido ao primeiro ângulo.",
                violated_contract="O ângulo de entrada não deve receber um deslocamento.",
                witness=(0.5, 1.2),
                unchanged_input=(1e16, 1.2),
                activation="A soma deve alterar o ângulo na precisão numérica utilizada.",
                interpretation="Em valores muito grandes o deslocamento pode ser arredondado.",
            ),
            MutationSpec(
                id=MutationId.AMPLITUDE_ABSOLUTE_VALUES,
                encoder=EncoderKind.AMPLITUDE,
                description="Descarta os sinais antes da preparação das amplitudes.",
                violated_contract="Os sinais relativos das amplitudes reais devem ser preservados.",
                witness=(-1.0, 1.0, 1.0, 1.0),
                unchanged_input=(-1.0, -2.0, -3.0, -4.0),
                activation="O vetor precisa conter valores não nulos de sinais diferentes.",
                interpretation=(
                    "Sinais todos negativos mudam só a fase global; Z não distingue sinais."
                ),
            ),
            MutationSpec(
                id=MutationId.AMPLITUDE_REVERSE_QUBIT_ORDER,
                encoder=EncoderKind.AMPLITUDE,
                description="Inverte a ordem dos qubits após preparar as amplitudes.",
                violated_contract=(
                    "Cada componente deve ocupar seu índice na ordem nativa do Qiskit."
                ),
                witness=(1.0, 2.0, 3.0, 4.0),
                unchanged_input=(1.0, 1.0, 1.0, 1.0),
                activation="A permutação de índices deve alterar o estado além da fase global.",
                interpretation="A inversão dos bits do índice não equivale a inverter o vetor.",
            ),
            MutationSpec(
                id=MutationId.AMPLITUDE_OMIT_ROOT_ROTATION,
                encoder=EncoderKind.AMPLITUDE,
                description="Omite a rotação RY da raiz da árvore, aplicada no qubit n - 1.",
                violated_contract=(
                    "A raiz deve distribuir as amplitudes entre os ramos do qubit n - 1."
                ),
                witness=(1.0, 1.0, 1.0, 1.0),
                unchanged_input=(1.0, 1.0, 0.0, 0.0),
                activation="A rotação da raiz deve alterar o estado além de uma fase global.",
                interpretation="Remover uma raiz de ângulo zero não altera o estado.",
            ),
        )
    }
)

CONTROL_CATALOG: Mapping[ControlId, ControlSpec] = MappingProxyType(
    {
        specification.id: specification
        for specification in (
            ControlSpec(
                id=ControlId.BASIS_DOUBLE_X,
                encoder=EncoderKind.BASIS,
                witness=(1, 0),
                description="Acrescenta duas portas X consecutivas no qubit do primeiro bit.",
                proof="X aplicada duas vezes é a identidade: X X = I.",
            ),
            ControlSpec(
                id=ControlId.ANGLE_FULL_TURN,
                encoder=EncoderKind.ANGLE,
                witness=(0.5, 1.2),
                description=(
                    "Acrescenta uma rotação RY de uma volta completa no qubit do primeiro ângulo."
                ),
                proof="RY(2 pi) = -I, portanto a composição muda só a fase global.",
            ),
            ControlSpec(
                id=ControlId.AMPLITUDE_GLOBAL_SIGN,
                encoder=EncoderKind.AMPLITUDE,
                witness=(-1.0, 1.0, 1.0, 1.0),
                description="Troca o sinal de todos os valores antes de normalizar.",
                proof="A normalização de -x produz -|psi>, o mesmo estado físico.",
            ),
        )
    }
)


def _remove_operation_on_qubit(
    circuit: QuantumCircuit, operation_type: type[Gate], qubit_index: int
) -> None:
    """Remove só a primeira porta correspondente; preserva o circuito se ela não existir."""
    # Conferir o alvo evita remover a porta de outra feature quando a porta desejada não existe.
    # Exigir uma porta de um único qubit também preserva as rotações controladas.
    for position, instruction in enumerate(circuit.data):
        if (
            isinstance(instruction.operation, operation_type)
            and len(instruction.qubits) == 1
            and circuit.find_bit(instruction.qubits[0]).index == qubit_index
        ):
            del circuit.data[position]
            return


def build_mutant(
    encoder: EncoderKind, values: NumericVector, mutation: MutationId
) -> QuantumCircuit:
    """Constrói um mutante compatível, validando a entrada antes de transformá-la.

    A entrada do chamador é preservada. Uma transformação pode ser inativa
    para uma entrada, conforme os exemplos e condições do catálogo.
    """
    if not isinstance(encoder, EncoderKind):
        raise TypeError("encoder must be an EncoderKind member.")
    if not isinstance(mutation, MutationId):
        raise TypeError("mutation must be a MutationId member.")
    if MUTATION_CATALOG[mutation].encoder is not encoder:
        raise ValueError("The mutation does not belong to the selected encoder.")

    if encoder is EncoderKind.BASIS:
        bits = validate_basis_input(values)
        if mutation is MutationId.BASIS_REVERSE_FEATURES:
            return basis_encode(bits[::-1])
        circuit = basis_encode(bits)
        _remove_operation_on_qubit(circuit, XGate, circuit.num_qubits - 1)
        return circuit

    if encoder is EncoderKind.ANGLE:
        angles = validate_angle_input(values)
        if mutation is MutationId.ANGLE_REPLACE_RY_WITH_RX:
            circuit = QuantumCircuit(len(angles), name=mutation.value)
            for index, angle in enumerate(angles):
                # Só o eixo muda; a associação entre feature e qubit permanece a do encoder.
                circuit.rx(float(angle), circuit.num_qubits - 1 - index)
            return circuit
        if mutation is MutationId.ANGLE_NEGATE_ANGLES:
            return angle_encode(-angles)
        if mutation is MutationId.ANGLE_REVERSE_FEATURES:
            return angle_encode(angles[::-1])
        # A validação devolveu uma cópia; estas alterações não modificam a entrada do chamador.
        if mutation is MutationId.ANGLE_SCALE_FIRST_ANGLE:
            angles[0] = float(angles[0]) * FIRST_ANGLE_SCALE_FACTOR
        else:
            angles[0] += FIRST_ANGLE_OFFSET_RADIANS
        return angle_encode(angles)

    amplitudes = validate_amplitude_input(values)
    if mutation is MutationId.AMPLITUDE_ABSOLUTE_VALUES:
        return amplitude_encode(abs(amplitudes))
    circuit = amplitude_encode(amplitudes)
    if mutation is MutationId.AMPLITUDE_REVERSE_QUBIT_ORDER:
        # Trocar qubits inverte os bits dos índices das amplitudes, não a lista de valores.
        for left in range(circuit.num_qubits // 2):
            circuit.swap(left, circuit.num_qubits - left - 1)
    else:
        _remove_operation_on_qubit(circuit, RYGate, circuit.num_qubits - 1)
    return circuit


def build_control(
    encoder: EncoderKind, values: NumericVector, control: ControlId
) -> QuantumCircuit:
    """Constrói um controle de equivalência, mantendo a entrada recebida intacta."""
    if not isinstance(encoder, EncoderKind):
        raise TypeError("encoder must be an EncoderKind member.")
    if not isinstance(control, ControlId):
        raise TypeError("control must be a ControlId member.")
    if CONTROL_CATALOG[control].encoder is not encoder:
        raise ValueError("The control does not belong to the selected encoder.")

    if encoder is EncoderKind.BASIS:
        circuit = basis_encode(validate_basis_input(values))
        first_qubit = circuit.num_qubits - 1
        circuit.x(first_qubit)
        circuit.x(first_qubit)
        return circuit
    if encoder is EncoderKind.ANGLE:
        angles = validate_angle_input(values)
        circuit = angle_encode(angles)
        # Uma porta separada preserva a volta completa quando somar 2*pi perderia o incremento.
        # RY(2*pi) = -I muda só a fase global neste contrato de preparação de estados.
        circuit.ry(FULL_TURN_RADIANS, circuit.num_qubits - 1)
        return circuit
    amplitudes = validate_amplitude_input(values)
    return amplitude_encode(-amplitudes)
