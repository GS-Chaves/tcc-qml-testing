"""Suítes de avaliação S1, S2 e S3 construídas sobre os encoders e seus oráculos.

Este pacote não qualifica os encoders (isso já é feito em qml_encoding.qualification);
ele avalia se um conjunto de testes é capaz de perceber desvios do contrato, usando
os oráculos e observações independentes definidos em oracles.py e observations.py.
"""

from qml_encoding.suites.common import SuiteResult
from qml_encoding.suites.invalid_inputs import (
    InvalidInputResult,
    ValidInputResult,
    run_invalid_inputs,
    run_valid_inputs,
)
from qml_encoding.suites.s1_fixed import S1_CASES, run_s1
from qml_encoding.suites.s2_generated import generate_s2_cases, run_s2
from qml_encoding.suites.s3_metamorphic import S3_RELATIONS, MetamorphicResult, run_s3

__all__ = [
    "S1_CASES",
    "S3_RELATIONS",
    "InvalidInputResult",
    "MetamorphicResult",
    "SuiteResult",
    "ValidInputResult",
    "generate_s2_cases",
    "run_invalid_inputs",
    "run_valid_inputs",
    "run_s1",
    "run_s2",
    "run_s3",
]
