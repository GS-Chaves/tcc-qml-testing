"""Encoders que produzem circuitos unitários a partir de dados clássicos."""

from qml_encoding.encoders.amplitude import amplitude_encode
from qml_encoding.encoders.angle import angle_encode
from qml_encoding.encoders.basis import basis_encode

__all__ = ["amplitude_encode", "angle_encode", "basis_encode"]
