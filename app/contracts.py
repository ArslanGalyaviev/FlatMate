from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.models import Flat, User

pdfmetrics.registerFont(
    TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
)


def generate_contract(owner: User, tenant: User, flat: Flat, application_id: int):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=50,
        rightMargin=50,
        topMargin=40,
        bottomMargin=40,
    )

    title = ParagraphStyle(
        "title",
        fontName="DejaVu",
        fontSize=15,
        leading=20,
        alignment=TA_CENTER,
        spaceAfter=15,
    )

    heading = ParagraphStyle(
        "heading",
        fontName="DejaVu",
        fontSize=12,
        leading=16,
        spaceBefore=12,
        spaceAfter=6,
    )

    text = ParagraphStyle(
        "text", fontName="DejaVu", fontSize=10, leading=15, spaceAfter=5
    )

    elements = []

    elements.append(
        Paragraph(f"ДОГОВОР НАЙМА ЖИЛОГО ПОМЕЩЕНИЯ № {application_id}", title)
    )

    elements.append(
        Paragraph(f"г. {escape(flat.city)}, {date.today().strftime('%d.%m.%Y')}", text)
    )

    elements.append(
        Paragraph(
            f"{escape(owner.full_name)}, именуемый в дальнейшем "
            f"«Наймодатель», и {escape(tenant.full_name)}, именуемый "
            f"в дальнейшем «Наниматель», заключили настоящий договор "
            f"о нижеследующем.",
            text,
        )
    )

    elements.append(Paragraph("1. Предмет договора", heading))

    elements.append(
        Paragraph(
            f"1.1. Наймодатель предоставляет Нанимателю жилое помещение "
            f"по адресу: {escape(flat.city)}, {escape(flat.address)}.",
            text,
        )
    )

    elements.append(
        Paragraph(f"1.2. Общая площадь помещения составляет {flat.square} м².", text)
    )

    elements.append(Paragraph("1.3. Помещение предоставляется для проживания.", text))

    elements.append(Paragraph("2. Стоимость и порядок оплаты", heading))

    price = f"{flat.price:,}".replace(",", " ")

    elements.append(
        Paragraph(f"2.1. Ежемесячная плата составляет {price} рублей.", text)
    )

    elements.append(
        Paragraph("2.2. Срок внесения оплаты: до _____ числа каждого месяца.", text)
    )

    elements.append(
        Paragraph("2.3. Размер обеспечительного платежа: __________ рублей.", text)
    )

    elements.append(Paragraph("3. Права и обязанности сторон", heading))

    elements.append(
        Paragraph(
            "3.1. Наймодатель обязуется предоставить помещение "
            "в состоянии, пригодном для проживания.",
            text,
        )
    )

    elements.append(
        Paragraph(
            "3.2. Наниматель обязуется своевременно вносить оплату "
            "и обеспечивать сохранность имущества.",
            text,
        )
    )

    elements.append(Paragraph("4. Срок действия договора", heading))

    elements.append(
        Paragraph("4.1. Договор действует с ____________ по ____________.", text)
    )

    elements.append(Paragraph("5. Реквизиты и подписи сторон", heading))

    for role, user in [("Наймодатель", owner), ("Наниматель", tenant)]:
        elements.append(Paragraph(f"{role}: {escape(user.full_name)}", text))

        elements.append(
            Paragraph(
                f"Паспорт: {escape(user.passport_series)} "
                f"{escape(user.passport_number)}, "
                f"выдан {escape(user.passport_issued_by)}, "
                f"{user.passport_issue_date.strftime('%d.%m.%Y')}",
                text,
            )
        )

        elements.append(Paragraph(f"Телефон: {escape(user.phone)}", text))

        elements.append(Paragraph("Подпись: ____________________", text))
        elements.append(Spacer(1, 10))

    elements.append(Paragraph("FlatMate | Демонстрационный шаблон договора", text))

    document.build(elements)

    return buffer.getvalue()
