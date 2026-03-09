import io
import os
from datetime import date
from decimal import Decimal, InvalidOperation

import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

LOGO_PATH = "victor.png"

st.set_page_config(
    page_title="Cotizador FID Servicios",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .block-container {
            max-width: 1180px;
            padding-top: 1rem;
            padding-bottom: 3rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }

        .main-card {
            border: 1px solid rgba(128,128,128,0.25);
            border-radius: 18px;
            padding: 1rem;
            background: rgba(255,255,255,0.03);
            box-shadow: none;
            margin-bottom: 1rem;
        }

        .section-title {
            font-size: 1.05rem;
            font-weight: 700;
            margin-bottom: 0.75rem;
        }

        .muted {
            color: #9ca3af;
            font-size: 0.93rem;
        }

        div[data-testid="stMetric"] {
            border: 1px solid rgba(128,128,128,0.25);
            border-radius: 16px;
            padding: 0.75rem;
            background: rgba(255,255,255,0.03);
        }

        div[data-testid="stMetricLabel"] {
            font-weight: 600;
        }

        .app-logo-wrap {
            display: flex;
            align-items: center;
            gap: 14px;
            margin-bottom: 0.5rem;
        }

        .app-logo-wrap img {
            max-height: 68px;
            width: auto;
            border-radius: 10px;
        }

        .app-logo-text {
            display: flex;
            flex-direction: column;
        }

        .app-logo-text h1 {
            margin: 0;
            line-height: 1.1;
        }

        .app-logo-text p {
            margin: 0.2rem 0 0 0;
            color: #9ca3af;
        }

        @media (max-width: 768px) {
            .block-container {
                padding-left: 0.7rem;
                padding-right: 0.7rem;
            }

            .app-logo-wrap {
                flex-direction: column;
                align-items: flex-start;
            }

            button[kind="primary"], button[kind="secondary"] {
                min-height: 46px;
                border-radius: 14px;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================
# Utilidades
# =========================
def to_decimal(value, default="0") -> Decimal:
    try:
        if value is None or value == "":
            return Decimal(default)
        text = str(value).replace("$", "").replace(".", "").replace(",", ".").strip()
        return Decimal(text)
    except (InvalidOperation, ValueError):
        return Decimal(default)


def format_clp(value: Decimal | float | int) -> str:
    amount = int(Decimal(value).quantize(Decimal("1")))
    return f"${amount:,}".replace(",", ".")


def safe_text(value) -> str:
    return "" if value is None else str(value)


# =========================
# Estado inicial
# =========================
def get_default_items() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Cantidad": 1, "Descripción": "", "Precio Unitario": 0},
            {"Cantidad": 1, "Descripción": "", "Precio Unitario": 0},
            {"Cantidad": 1, "Descripción": "", "Precio Unitario": 0},
        ]
    )


if "items_df" not in st.session_state:
    st.session_state.items_df = get_default_items()


# =========================
# PDF
# =========================
def build_pdf(data: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )

    styles = getSampleStyleSheet()
    style_normal = ParagraphStyle(
        "normal_small",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=11,
        alignment=TA_LEFT,
    )
    style_bold = ParagraphStyle(
        "bold_small",
        parent=style_normal,
        fontName="Helvetica-Bold",
    )
    style_title = ParagraphStyle(
        "title",
        parent=style_bold,
        fontSize=13,
        leading=15,
    )
    style_right = ParagraphStyle(
        "right",
        parent=style_normal,
        alignment=TA_RIGHT,
    )

    elements = []

    # Encabezado con logo
    logo_cell = Paragraph("", style_normal)
    if os.path.exists(LOGO_PATH):
        try:
            logo = Image(LOGO_PATH, width=36 * mm, height=16 * mm)
            logo.hAlign = "LEFT"
            logo_cell = logo
        except Exception:
            logo_cell = Paragraph("", style_normal)

    top_header_data = [
        [
            logo_cell,
            Paragraph(
                f"<b>N° Cotización:</b> {data['quote_number']}<br/>"
                f"<b>Fecha:</b> {data['quote_date']}<br/>"
                f"<b>Validez:</b> {data['validity']}<br/>"
                f"<b>Condición Pago:</b> {data['payment_terms']}",
                style_normal,
            ),
        ]
    ]
    top_header = Table(top_header_data, colWidths=[118 * mm, 58 * mm])
    top_header.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(top_header)
    elements.append(Spacer(1, 4))

    header_data = [
        [Paragraph(f"<b>{data['issuer_name']}</b>", style_title), ""],
        [Paragraph(f"<b>Dirección:</b> {data['issuer_address']}", style_normal), ""],
        [Paragraph(f"<b>RUT:</b> {data['issuer_rut']}", style_normal), ""],
        [Paragraph(f"<b>Correo:</b> {data['issuer_email']}", style_normal), ""],
        [Paragraph(f"<b>Teléfono:</b> {data['issuer_phone']}", style_normal), ""],
    ]
    header_table = Table(header_data, colWidths=[118 * mm, 58 * mm])
    header_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("SPAN", (1, 0), (1, 4)),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 6))

    info_data = [
        [
            Paragraph(f"<b>Nombre contacto:</b> {data['contact_name']}", style_normal),
            Paragraph(f"<b>Máquina:</b> {data['machine_name']}", style_normal),
        ],
        [
            Paragraph(f"<b>Empresa:</b> {data['client_company']}", style_normal),
            Paragraph(f"<b>Marca:</b> {data['brand']}", style_normal),
        ],
        [
            Paragraph(f"<b>RUT:</b> {data['client_rut']}", style_normal),
            Paragraph(f"<b>Modelo:</b> {data['model']}", style_normal),
        ],
        [
            Paragraph(f"<b>Dirección:</b> {data['client_address']}", style_normal),
            Paragraph(f"<b>Serie:</b> {data['serial_number']}", style_normal),
        ],
        [
            Paragraph(f"<b>Ciudad:</b> {data['city']}", style_normal),
            Paragraph(f"<b>Horómetro:</b> {data['hour_meter']}", style_normal),
        ],
        [
            Paragraph(f"<b>Teléfono:</b> {data['client_phone']}", style_normal),
            "",
        ],
        [
            Paragraph(f"<b>Correo:</b> {data['client_email']}", style_normal),
            "",
        ],
    ]
    info_table = Table(info_data, colWidths=[88 * mm, 88 * mm])
    info_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(info_table)
    elements.append(Spacer(1, 8))

    item_rows = [[
        Paragraph("<b>CANT.</b>", style_normal),
        Paragraph("<b>DESCRIPCIÓN</b>", style_normal),
        Paragraph("<b>PRECIO UNITARIO</b>", style_right),
        Paragraph("<b>TOTAL LÍNEA</b>", style_right),
    ]]

    for row in data["items"]:
        item_rows.append(
            [
                Paragraph(str(row["cantidad"]), style_normal),
                Paragraph(safe_text(row["descripcion"]), style_normal),
                Paragraph(format_clp(row["precio_unitario"]), style_right),
                Paragraph(format_clp(row["total_linea"]), style_right),
            ]
        )

    item_table = Table(item_rows, colWidths=[18 * mm, 92 * mm, 34 * mm, 32 * mm], repeatRows=1)
    item_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDEDED")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(item_table)
    elements.append(Spacer(1, 6))

    totals_data = [
        [Paragraph("<b>SUBTOTAL:</b>", style_right), Paragraph(format_clp(data["subtotal"]), style_right)],
        [Paragraph("<b>IVA (19%):</b>", style_right), Paragraph(format_clp(data["iva"]), style_right)],
        [Paragraph("<b>TOTAL:</b>", style_right), Paragraph(format_clp(data["total"]), style_right)],
    ]
    totals_table = Table(totals_data, colWidths=[144 * mm, 32 * mm])
    totals_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(totals_table)
    elements.append(Spacer(1, 10))

    obs_text = data["observations"].strip() or "Sin observaciones."
    obs_data = [
        [Paragraph("<b>Observaciones:</b>", style_bold)],
        [Paragraph(obs_text.replace("\n", "<br/>"), style_normal)],
        [Paragraph(f"<b>Presupuesto elaborado por:</b> {data['prepared_by']}", style_normal)],
    ]
    obs_table = Table(obs_data, colWidths=[176 * mm])
    obs_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.8, colors.black),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(obs_table)

    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf


# =========================
# Header App
# =========================
if os.path.exists(LOGO_PATH):
    st.markdown('<div class="app-logo-wrap">', unsafe_allow_html=True)
    col_logo, col_text = st.columns([1, 5])
    with col_logo:
        st.image(LOGO_PATH, width=120)
    with col_text:
        st.title("Generador de cotizaciones")
        st.caption("Completa el formulario, revisa los cálculos y descarga el PDF listo.")
    st.markdown("</div>", unsafe_allow_html=True)
else:
    st.title("Generador de cotizaciones")
    st.caption("Completa el formulario, revisa los cálculos y descarga el PDF listo.")


# =========================
# Sidebar
# =========================
with st.sidebar:
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, width=180)

    st.subheader("Empresa emisora")
    issuer_name = st.text_input("Razón social", value="FID SERVICIOS SPA")
    issuer_address = st.text_input("Dirección emisor", value="Pasaje 1 113 Valle Las Palmas Teno")
    issuer_rut = st.text_input("RUT emisor", value="78.038.205-8")
    issuer_email = st.text_input("Correo emisor", value="fidservicios.maquinaria@gmail.com")
    issuer_phone = st.text_input("Teléfono emisor", value="")
    prepared_by = st.text_input("Presupuesto elaborado por", value="")


# =========================
# Formulario principal
# =========================
st.markdown('<div class="main-card">', unsafe_allow_html=True)
col1, col2 = st.columns(2)

with col1:
    st.markdown('<div class="section-title">Datos de cotización</div>', unsafe_allow_html=True)
    quote_number = st.text_input("N° cotización", value="165")
    quote_date = st.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
    validity = st.text_input("Validez", value="15 días")
    payment_terms = st.text_input("Condición de pago", value="Contado")

with col2:
    st.markdown('<div class="section-title">Cliente</div>', unsafe_allow_html=True)
    contact_name = st.text_input("Nombre contacto", value="")
    client_company = st.text_input("Empresa", value="")
    client_rut = st.text_input("RUT cliente", value="")
    client_address = st.text_input("Dirección cliente", value="")
    city = st.text_input("Ciudad", value="")
    client_phone = st.text_input("Teléfono cliente", value="")
    client_email = st.text_input("Correo cliente", value="")
st.markdown("</div>", unsafe_allow_html=True)

st.markdown('<div class="main-card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Datos de la máquina</div>', unsafe_allow_html=True)
m1, m2, m3, m4 = st.columns(4)

with m1:
    machine_name = st.text_input("Máquina", value="")
with m2:
    brand = st.text_input("Marca", value="")
with m3:
    model = st.text_input("Modelo", value="")
with m4:
    serial_number = st.text_input("Serie", value="")

hour_meter = st.text_input("Horómetro", value="")
st.markdown("</div>", unsafe_allow_html=True)

st.markdown('<div class="main-card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Ítems</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="muted">Agrega cantidades, descripción y precio unitario. El total se calcula automáticamente.</div>',
    unsafe_allow_html=True,
)

edited_df = st.data_editor(
    st.session_state.items_df,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Cantidad": st.column_config.NumberColumn("Cantidad", min_value=0, step=1),
        "Descripción": st.column_config.TextColumn("Descripción", width="large"),
        "Precio Unitario": st.column_config.NumberColumn("Precio Unitario", min_value=0, step=100),
    },
    hide_index=True,
    key="items_editor",
)
st.markdown("</div>", unsafe_allow_html=True)

clean_rows = []
for _, row in edited_df.iterrows():
    cantidad = to_decimal(row.get("Cantidad", 0))
    descripcion = safe_text(row.get("Descripción", "")).strip()
    precio = to_decimal(row.get("Precio Unitario", 0))

    if descripcion or cantidad > 0 or precio > 0:
        total_linea = cantidad * precio
        clean_rows.append(
            {
                "cantidad": int(cantidad),
                "descripcion": descripcion,
                "precio_unitario": precio,
                "total_linea": total_linea,
            }
        )

subtotal = sum((row["total_linea"] for row in clean_rows), Decimal("0"))
iva = (subtotal * Decimal("0.19")).quantize(Decimal("1"))
total = subtotal + iva

sum_df = pd.DataFrame(
    [
        {
            "Cantidad": row["cantidad"],
            "Descripción": row["descripcion"],
            "Precio Unitario": format_clp(row["precio_unitario"]),
            "Total Línea": format_clp(row["total_linea"]),
        }
        for row in clean_rows
    ]
)

st.markdown('<div class="main-card">', unsafe_allow_html=True)
left, right = st.columns([2, 1])

with left:
    st.markdown('<div class="section-title">Vista previa de ítems</div>', unsafe_allow_html=True)
    st.dataframe(
        sum_df if not sum_df.empty else pd.DataFrame(columns=["Cantidad", "Descripción", "Precio Unitario", "Total Línea"]),
        use_container_width=True,
        hide_index=True,
    )

with right:
    st.markdown('<div class="section-title">Totales</div>', unsafe_allow_html=True)
    st.metric("Subtotal", format_clp(subtotal))
    st.metric("IVA (19%)", format_clp(iva))
    st.metric("Total", format_clp(total))

st.markdown("</div>", unsafe_allow_html=True)

st.markdown('<div class="main-card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">Observaciones</div>', unsafe_allow_html=True)
observations = st.text_area(
    "Observaciones",
    value="Mantención preventiva y evaluación de equipo.",
    height=120,
    label_visibility="collapsed",
)
st.markdown("</div>", unsafe_allow_html=True)

pdf_data = {
    "issuer_name": issuer_name,
    "issuer_address": issuer_address,
    "issuer_rut": issuer_rut,
    "issuer_email": issuer_email,
    "issuer_phone": issuer_phone,
    "prepared_by": prepared_by,
    "quote_number": quote_number,
    "quote_date": quote_date.strftime("%d/%m/%Y"),
    "validity": validity,
    "payment_terms": payment_terms,
    "contact_name": contact_name,
    "client_company": client_company,
    "client_rut": client_rut,
    "client_address": client_address,
    "city": city,
    "client_phone": client_phone,
    "client_email": client_email,
    "machine_name": machine_name,
    "brand": brand,
    "model": model,
    "serial_number": serial_number,
    "hour_meter": hour_meter,
    "items": clean_rows,
    "subtotal": subtotal,
    "iva": iva,
    "total": total,
    "observations": observations,
}

is_valid = bool(contact_name and client_company and len(clean_rows) > 0)
if not is_valid:
    st.warning("Para generar el PDF, completa al menos nombre de contacto, empresa y un ítem de cotización.")

pdf_bytes = build_pdf(pdf_data) if is_valid else None

c1, c2 = st.columns(2)
with c1:
    st.download_button(
        label="Descargar PDF",
        data=pdf_bytes if pdf_bytes else b"",
        file_name=f"Cotizacion_{quote_number}.pdf",
        mime="application/pdf",
        disabled=not is_valid,
        use_container_width=True,
    )

with c2:
    if st.button("Limpiar ítems", use_container_width=True):
        st.session_state.items_df = get_default_items()
        st.rerun()

st.divider()
# with st.expander("Siguiente mejora recomendada"):
#     st.write(
#         "Después de dejar este flujo funcionando, el siguiente paso ideal es guardar cada cotización en una base de datos, "
#         "numerarlas automáticamente y agregar historial."
#     )