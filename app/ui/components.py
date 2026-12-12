"""Componentes de interfaz reutilizables (tarjetas, KPIs, pills, filas)."""

from __future__ import annotations

import html

import streamlit as st

CSSPAD = "SV_PAD_NONCE"  # marcador usado por `app/ui/layout.py`


def esc(value) -> str:
    return html.escape("" if value is None else str(value))


def icon(name: str, size: int = 20, stroke: float = 1.8) -> str:
    """Icono SVG en linea (estilo linea, sin dependencias externas)."""
    paths = {
        "cross": '<path d="M12 4v16M4 12h16"/>',
        "calendar": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18"/>',
        "patient": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
        "users": '<circle cx="9" cy="8" r="3.5"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M16 5.5a3.5 3.5 0 0 1 0 6.9M18 20a6 6 0 0 0-3-5.2"/>',
        "money": '<rect x="2" y="6" width="20" height="12" rx="3"/><circle cx="12" cy="12" r="3"/><path d="M6 12h.01M18 12h.01"/>',
        "receipt": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
        "card": '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20"/>',
        "wallet": '<rect x="2" y="6" width="20" height="14" rx="3"/><path d="M16 13h3"/><path d="M2 9V7a2 2 0 0 1 2-2h12"/>',
        "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        "waiting": '<path d="M4 19V7a2 2 0 0 1 2-2h9l5 5v9a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M14 5v5h5"/><path d="M9 14h6M9 17h4"/>',
        "tag": '<path d="M3 12V5a2 2 0 0 1 2-2h7l9 9-9 9z"/><circle cx="7.5" cy="7.5" r="1.4"/>',
        "percent": '<path d="M19 5 5 19"/><circle cx="7" cy="7" r="2.4"/><circle cx="17" cy="17" r="2.4"/>',
        "zap": '<path d="M13 2 4 14h6l-1 8 9-12h-6z"/>',
        "building": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2"/>',
        "stethoscope": '<path d="M6 3v6a5 5 0 0 0 10 0V3"/><path d="M6 3a2 2 0 0 0-2 2M16 3a2 2 0 0 1 2 2"/><path d="M11 14v3a4 4 0 0 0 8 0v-2"/><circle cx="19" cy="12" r="2"/>',
        "shield": '<path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6z"/><path d="m9 12 2 2 4-4"/>',
        "key": '<circle cx="8" cy="15" r="4"/><path d="m11 12 9-9M17 6l2 2M15 8l2 2"/>',
        "flag": '<path d="M5 21V4h8l-1 3h7v9h-8l-1-3H5"/>',
        "chart": '<path d="M4 20V4M4 20h16"/><path d="M8 17v-4M12 17V9M16 17v-6M20 17V6"/>',
        "trend": '<path d="M3 17 9 11l4 4 8-8"/><path d="M15 7h6v6"/>',
        "cancel": '<circle cx="12" cy="12" r="9"/><path d="m8 8 8 8M16 8l-8 8"/>',
        "debt": '<path d="M4 6h16v12H4z"/><path d="M8 14h8M8 10h4"/><circle cx="16" cy="6" r="3"/>',
        "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
        "logout": '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 8l-4 4 4 4M6 12h10"/>',
        "home": '<path d="M4 11 12 4l8 7v8a2 2 0 0 1-2 2h-4v-6H10v6H6a2 2 0 0 1-2-2z"/>',
        "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
        "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
        "check": '<path d="M4 12l5 5L20 6"/>',
        "phone": '<path d="M5 4h4l2 5-3 2a12 12 0 0 0 5 5l2-3 5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    }
    body = paths.get(name, paths["info"])
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" '
        f'stroke-linejoin="round">{body}</svg>'
    )


def logo(color: str = "#0E7C86", text_color: str = "#FFFFFF", subtitle: str = "Centro Médico") -> str:
    mark = icon("cross", 24, 2.6).replace("<svg", '<svg style="color:' + color + '"')
    # Una sola linea: st.markdown interpreta la HTML indentada como bloque de codigo.
    return (
        f'<div class="sv-logo"><div class="sv-logo-mark">{mark}</div>'
        f'<div class="sv-logo-text" style="color:{text_color}">'
        f"<b>Salud Vital</b><span>{esc(subtitle)}</span></div></div>"
    )


def page_header(title: str, subtitle: str = "", eyebrow: str = "") -> None:
    eb = f'<div class="sv-eyebrow">{esc(eyebrow)}</div>' if eyebrow else ""
    sub = f'<div class="sv-hint">{esc(subtitle)}</div>' if subtitle else ""
    st.markdown(f'{eb}<h1>{esc(title)}</h1>{sub}', unsafe_allow_html=True)


def section(title: str, subtitle: str = "") -> None:
    sub = f' <span class="sv-hint">&nbsp;· {esc(subtitle)}</span>' if subtitle else ""
    st.markdown(
        f'<div class="sv-section"><span class="sv-dot"></span>{esc(title)}{sub}</div>',
        unsafe_allow_html=True,
    )


def kpi(label: str, value: str, sub: str = "", ic: str = "chart", tone: str = "") -> str:
    tone_cls = f" is-{tone}" if tone else ""
    sub_html = f'<div class="sv-kpi-sub">{esc(sub)}</div>' if sub else ""
    return f"""
    <div class="sv-card sv-kpi">
      <div class="sv-kpi-top">
        <div class="sv-kpi-icon{tone_cls}">{icon(ic, 20)}</div>
        <div class="sv-kpi-label">{esc(label)}</div>
      </div>
      <div class="sv-kpi-value">{esc(value)}</div>
      {sub_html}
    </div>"""


def pills(items: list[tuple[str, str]]) -> str:
    """items = [(texto, tono)]; tono en '', ok, warn, danger, info, muted."""
    out = []
    for text, tone in items:
        cls = f" is-{tone}" if tone else ""
        out.append(f'<span class="sv-pill{cls}">{esc(text)}</span>')
    return " ".join(out)


# Mapeo de estados del dominio a tono visual.
STATE_TONE = {
    "programada": "",
    "en curso": "info",
    "finalizada": "ok",
    "cancelada": "danger",
    "no asistió": "muted",
    "en espera": "warn",
    "atendida": "ok",
    "pagada": "ok",
    "parcial": "warn",
    "pendiente": "warn",
    "vigente": "",
    "vencida": "danger",
    "saldada": "ok",
    "activo": "ok",
    "inactivo": "muted",
    "vigente (convenio)": "ok",
    "vencido": "danger",
    "alta": "danger",
    "media": "warn",
    "baja": "muted",
}


def state_pill(state: str) -> str:
    tone = STATE_TONE.get(state.strip().lower(), "")
    return pills([(state, tone)])


def row(avatar: str, strong: str, soft: str, end_html: str = "") -> str:
    return f"""
    <div class="sv-row">
      <div class="sv-avatar">{esc(avatar)}</div>
      <div class="sv-grow">
        <div class="sv-strong">{esc(strong)}</div>
        <div class="sv-soft">{soft}</div>
      </div>
      <div class="sv-end">{end_html}</div>
    </div>"""


def rows(items: list[str]) -> None:
    if not items:
        st.markdown('<div class="sv-soft" style="padding:.6rem 0">Sin registros.</div>',
                    unsafe_allow_html=True)
        return
    st.markdown(f'<div class="sv-rows">{"".join(items)}</div>', unsafe_allow_html=True)


def bar_row(name: str, pct: float, value_label: str, wide: bool = False) -> str:
    """Fila con nombre, barra de progreso y valor. `wide` da mas espacio al nombre."""
    pct = max(0.0, min(100.0, pct))
    cls = " sv-bar-wrap-wide" if wide else ""
    return (
        f'<div class="sv-bar-wrap{cls}">'
        f'<div class="sv-bar-name" title="{esc(name)}">{esc(name)}</div>'
        f'<div class="sv-bar-track"><div class="sv-bar-fill" style="width:{pct:.1f}%"></div></div>'
        f'<div class="sv-bar-value">{esc(value_label)}</div></div>'
    )


def note(text: str) -> None:
    st.markdown(f'<div class="sv-note">{esc(text)}</div>', unsafe_allow_html=True)


def avatar_initials(name: str) -> str:
    parts = [p for p in name.replace(".", " ").split() if p]
    letters = (parts[0][:1] + parts[-1][:1]).upper() if parts else "?"
    return letters
