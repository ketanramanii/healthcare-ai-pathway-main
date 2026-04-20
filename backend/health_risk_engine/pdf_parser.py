"""
health_risk_engine/pdf_parser.py

Strict, label-anchored parser for demo-level medical report extraction.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, Optional


ParsedReport = Dict[str, Any]


OUTPUT_FIELDS = (
    "name",
    "age",
    "sex",
    "glucose",
    "hba1c",
    "cholesterol",
    "hdl",
    "ldl",
    "triglycerides",
    "creatinine",
    "urea",
)


CRITICAL_FEATURES = ["age", "sex", "chol", "trestbps", "fbs"]


def parse_bp(bp: str) -> Optional[int]:
    """Extract systolic blood pressure from a value like '120/80'."""
    if bp is None:
        return None

    if isinstance(bp, (int, float)):
        systolic = int(bp)
        return systolic if 40 <= systolic <= 300 else None

    text = str(bp).strip()
    match = re.fullmatch(r"\s*(\d{2,3})\s*/\s*(\d{2,3})\s*", text)
    if not match:
        return None

    systolic = int(match.group(1))
    diastolic = int(match.group(2))
    if not (40 <= systolic <= 300 and 30 <= diastolic <= 200):
        return None

    return systolic


def _to_number(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number < 0:
        return None
    return int(number) if number.is_integer() else number


def _map_sex(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        if int(value) in (0, 1):
            return int(value)
        return None

    normalized = str(value).strip().lower()
    if normalized in {"m", "male"}:
        return 1
    if normalized in {"f", "female"}:
        return 0
    return None


def map_to_model_features(data: dict) -> dict:
    """Map parsed medical report data to the exact heart-model feature names."""
    data = data or {}

    glucose = _to_number(data.get("glucose"))
    blood_pressure = data.get("blood_pressure")
    if blood_pressure is None:
        blood_pressure = data.get("bp")

    return {
        "age": _to_number(data.get("age")),
        "sex": _map_sex(data.get("sex", data.get("gender"))),
        "chol": _to_number(data.get("cholesterol", data.get("chol"))),
        "fbs": None if glucose is None else int(glucose > 120),
        "trestbps": parse_bp(blood_pressure),
    }


def get_missing_features(mapped_data: dict) -> list:
    """Return missing critical model features only."""
    mapped_data = mapped_data or {}
    return [
        feature
        for feature in CRITICAL_FEATURES
        if mapped_data.get(feature) is None
    ]


def merge_reports(existing: dict, new: dict) -> dict:
    """Merge parsed reports. New non-None values override existing values."""
    merged = dict(existing or {})
    for key, value in (new or {}).items():
        if value is not None:
            merged[key] = value
    return merged


class MedicalReportParser:
    """Extract demographics and common lab values from medical report text."""

    KEYWORD_MAP = {
        "cholesterol": ["total cholesterol", "cholesterol total", "cholesterol"],
        "hdl": ["hdl cholesterol", "hdl-c", "hdl"],
        "ldl": ["ldl cholesterol", "ldl-c", "ldl"],
        "triglycerides": ["triglycerides", "triglyceride", "tg"],
        "hba1c": ["hba1c", "hb a1c", "glycosylated haemoglobin", "glycosylated hemoglobin"],
        "creatinine": ["serum creatinine", "creatinine"],
        "urea": ["blood urea", "serum urea", "urea"],
    }

    MODEL_FEATURE_MAP = {
        "glucose": ["Glucose", "glucose"],
        "hba1c": ["hba1c"],
        "cholesterol": ["chol", "cholesterol", "total_cholesterol"],
        "hdl": ["hdl"],
        "ldl": ["ldl"],
        "triglycerides": ["triglycerides"],
        "creatinine": ["creatinine"],
        "urea": ["urea"],
        "age": ["Age", "age"],
        "sex": ["sex", "gender"],
    }

    _NUMBER = r"([0-9]{1,4}(?:\.[0-9]+)?)"

    def parse(self, text: str) -> ParsedReport:
        normalized = self._normalize(text)

        parsed = {field: None for field in OUTPUT_FIELDS}
        parsed["name"] = self._extract_name(normalized)
        parsed["age"] = self._extract_age(normalized)
        parsed["sex"] = self._extract_sex(normalized)
        parsed["glucose"] = self._extract_glucose(normalized)

        for field in (
            "hba1c",
            "cholesterol",
            "hdl",
            "ldl",
            "triglycerides",
            "creatinine",
            "urea",
        ):
            parsed[field] = self._extract_by_keywords(normalized, self.KEYWORD_MAP[field])

        return parsed

    def extract_metrics(self, text: str) -> ParsedReport:
        """Backward-compatible wrapper used by upload routes."""
        return self.parse(text)

    def extract_from_pdf(self, file_path: str) -> ParsedReport:
        text = self._read_pdf_text(file_path)
        if not text:
            return {**{field: None for field in OUTPUT_FIELDS}, "error": "No text could be extracted from PDF"}
        return self.parse(text)

    @staticmethod
    def _normalize(text: str) -> str:
        text = text or ""
        text = text.replace("\r", "\n")
        text = re.sub(r"[|]+", " ", text)
        text = re.sub(r"[_]{2,}", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip().lower()

    def _extract_name(self, text: str) -> Optional[str]:
        stop_labels = (
            "age/sex",
            "age",
            "sex",
            "gender",
            "patient id",
            "patient no",
            "uhid",
            "lab no",
            "sample",
            "collected",
            "reported",
            "referred",
            "doctor",
        )
        stop = "|".join(re.escape(label) for label in stop_labels)
        patterns = [
            rf"\bpatient\s+name\s*[:\-]?\s*([a-z][a-z .'\-]{{1,80}}?)(?=\s+(?:{stop})\b|$)",
            rf"\bname\s+of\s+patient\s*[:\-]?\s*([a-z][a-z .'\-]{{1,80}}?)(?=\s+(?:{stop})\b|$)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if not match:
                continue
            name = self._clean_name(match.group(1))
            if name:
                return name
        return None

    @staticmethod
    def _clean_name(value: str) -> Optional[str]:
        value = re.sub(r"\b(mr|mrs|ms|miss|master|dr)\.?\b", "", value or "")
        value = re.sub(r"[^a-z .'\-]", " ", value)
        value = re.sub(r"\s+", " ", value).strip(" .-'")

        if not value:
            return None
        if len(value) < 3:
            return None
        if any(blocked in value for blocked in ("complete blood count", "blood report", "laboratory report")):
            return None

        parts = value.split()
        if len(parts) > 6:
            return None

        return " ".join(part.capitalize() for part in parts)

    def _extract_age(self, text: str) -> Optional[int]:
        patterns = [
            r"\bage\s*/\s*sex\s*[:\-]?\s*(\d{1,3})\s*(?:years?|yrs?|y)?\s*/\s*(?:male|female|m|f)\b",
            r"\bage\s*[:\-]?\s*(\d{1,3})\s*(?:years?|yrs?|y)?\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                age = self._to_int(match.group(1))
                if age is not None and 0 < age <= 120:
                    return age
        return None

    def _extract_sex(self, text: str) -> Optional[str]:
        patterns = [
            r"\bage\s*/\s*sex\s*[:\-]?\s*\d{1,3}\s*(?:years?|yrs?|y)?\s*/\s*(male|female|m|f)\b",
            r"\bsex\s*[:\-]?\s*(male|female|m|f)\b",
            r"\bgender\s*[:\-]?\s*(male|female|m|f)\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return self._normalize_sex(match.group(1))
        return None

    @staticmethod
    def _normalize_sex(value: str) -> Optional[str]:
        value = (value or "").strip().lower()
        if value in {"m", "male"}:
            return "male"
        if value in {"f", "female"}:
            return "female"
        return None

    def _extract_glucose(self, text: str) -> Optional[float]:
        fasting_patterns = [
            rf"\bfasting\s+(?:blood\s+)?(?:plasma\s+)?glucose\b[^\d]{{0,35}}{self._NUMBER}",
            rf"\bglucose\s+(?:plasma\s+)?fasting\b[^\d]{{0,35}}{self._NUMBER}",
            rf"\bfbs\b[^\d]{{0,35}}{self._NUMBER}",
        ]
        fasting = self._extract_from_patterns(text, fasting_patterns)
        if fasting is not None:
            return fasting

        mean_patterns = [
            rf"\bmean\s+blood\s+glucose\b[^\d]{{0,35}}{self._NUMBER}",
            rf"\bestimated\s+average\s+glucose\b[^\d]{{0,35}}{self._NUMBER}",
            rf"\beag\b[^\d]{{0,35}}{self._NUMBER}",
        ]
        return self._extract_from_patterns(text, mean_patterns)

    def _extract_by_keywords(self, text: str, keywords: Iterable[str]) -> Optional[float]:
        for keyword in keywords:
            escaped = re.escape(keyword.lower())
            patterns = [
                rf"\b{escaped}\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(?:result|value)?\s*[^\d]{{0,25}}{self._NUMBER}",
                rf"\b{escaped}\b\s+(?:serum|plasma|blood)?\s*[^\d]{{0,25}}{self._NUMBER}",
            ]
            value = self._extract_from_patterns(text, patterns)
            if value is not None:
                return value
        return None

    def _extract_from_patterns(self, text: str, patterns: Iterable[str]) -> Optional[float]:
        for pattern in patterns:
            match = re.search(pattern, text)
            if not match:
                continue
            value = self._to_float(match.group(1))
            if value is not None:
                return value
        return None

    @staticmethod
    def _to_float(value: str) -> Optional[float]:
        try:
            number = float(str(value).strip())
        except (TypeError, ValueError):
            return None
        if number < 0:
            return None
        return int(number) if number.is_integer() else number

    @staticmethod
    def _to_int(value: str) -> Optional[int]:
        try:
            return int(float(str(value).strip()))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _read_pdf_text(file_path: str) -> str:
        try:
            import pdfplumber

            with pdfplumber.open(file_path) as pdf:
                return "\n".join(page.extract_text() or "" for page in pdf.pages)
        except ImportError:
            pass

        try:
            import fitz

            document = fitz.open(file_path)
            try:
                return "\n".join(page.get_text() or "" for page in document)
            finally:
                document.close()
        except ImportError as exc:
            raise RuntimeError("PDF extraction requires pdfplumber or PyMuPDF") from exc


def get_pdf_parser() -> MedicalReportParser:
    return MedicalReportParser()
