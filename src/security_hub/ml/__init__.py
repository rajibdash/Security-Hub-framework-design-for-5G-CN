"""Dependency-free robust-baseline anomaly detection and training utilities."""

from .detector import RobustBaselineDetector
from .ota_detector import OtaSimulationDetector

__all__ = ["OtaSimulationDetector", "RobustBaselineDetector"]
