"""
Soporte ligero de internacionalización (i18n / l10n) para mensajes de API (Semana 9).
Soporta español ('es', por defecto) e inglés ('en') mediante cabecera Accept-Language.
"""
from typing import Dict, Optional

SUPPORTED_LANGUAGES = ("es", "en")
DEFAULT_LANGUAGE = "es"

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "es": {
        "sesion_invalida": "Sesión inválida o expirada",
        "datos_portal_invalidos": "No se pudieron validar los datos del portal institucional",
        "estudiante_no_registrado": "Estudiante no registrado en el sistema",
        "turno_no_activo": "No hay un turno activo en este momento",
        "turno_no_habilitado": "El turno solicitado no está habilitado",
        "turno_duplicado": "Ya tienes un turno asignado en la cola actual",
        "sin_raciones": "No quedan raciones disponibles para este turno",
        "sin_turno_activo": "No tienes un turno activo para esta operación",
        "turno_finalizado": "El turno ya fue finalizado o cancelado",
        "contrato_violado": "Violación de contrato interno de dominio",
        "servicio_no_disponible": "Servicio temporalmente no disponible, intenta en unos segundos",
        "error_interno": "Error interno del servidor",
        "ping_ok": "Backend ComedorUNI conectado correctamente",
    },
    "en": {
        "sesion_invalida": "Invalid or expired session",
        "datos_portal_invalidos": "Could not validate institutional portal data",
        "estudiante_no_registrado": "Student is not registered in the system",
        "turno_no_activo": "There is no active shift at this time",
        "turno_no_habilitado": "The requested shift is not enabled",
        "turno_duplicado": "You already have an assigned ticket in the current queue",
        "sin_raciones": "No rations remaining for this shift",
        "sin_turno_activo": "You do not have an active ticket for this operation",
        "turno_finalizado": "The ticket has already been completed or cancelled",
        "contrato_violado": "Internal domain contract violation",
        "servicio_no_disponible": "Service temporarily unavailable, please try again shortly",
        "error_interno": "Internal server error",
        "ping_ok": "ComedorUNI backend connected successfully",
    },
}


def parse_accept_language(header_value: Optional[str]) -> str:
    """Extrae el idioma preferido ('es' o 'en') de una cabecera Accept-Language."""
    if not header_value:
        return DEFAULT_LANGUAGE
    for part in header_value.split(","):
        code = part.split(";")[0].strip().lower()
        primary = code.split("-")[0]
        if primary in SUPPORTED_LANGUAGES:
            return primary
    return DEFAULT_LANGUAGE


def traducir(codigo: str, lang: str = DEFAULT_LANGUAGE, fallback: Optional[str] = None) -> str:
    """Devuelve el mensaje traducido para un código dado, o el fallback si no existe."""
    idioma = lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
    catalogo = TRANSLATIONS.get(idioma, {})
    if codigo in catalogo:
        return catalogo[codigo]
    if fallback is not None:
        return fallback
    return TRANSLATIONS[DEFAULT_LANGUAGE].get(codigo, codigo)
