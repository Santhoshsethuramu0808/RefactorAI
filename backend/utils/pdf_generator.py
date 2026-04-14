"""
PDF Generator - Generates PDF invoices using ReportLab
As per flow.md specification
"""
import os
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT


def generate_invoice_pdf(invoice_data):
    """
    Generate a professional invoice PDF from complete invoice data

    Args:
        invoice_data: Dictionary containing complete invoice information:
            - invoice_number: Invoice identifier
            - amount: Base amount
            - tax: Tax amount
            - total: Total amount
            - currency: Currency code
            - status: Payment status
            - payment_method: Payment method
            - payment_date: Payment date
            - due_date: Invoice due date
            - billing_period_start: Billing period start
            - billing_period_end: Billing period end
            - user_details: User information dict
            - plan_details: Plan information dict
            - company_details: Company information dict
            - created_at: Invoice creation date

    Returns:
        str: Path to the generated PDF file
    """
    # Create invoices directory if it doesn't exist
    invoices_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'invoices')
    os.makedirs(invoices_dir, exist_ok=True)

    # Generate file path
    filename = f"{invoice_data['invoice_number']}.pdf"
    file_path = os.path.join(invoices_dir, filename)

    # Create PDF document
    doc = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )

    # Build story (content elements)
    story = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=colors.HexColor('#2563eb'),
        spaceAfter=6,
        alignment=TA_RIGHT
    )

    subtitle_style = ParagraphStyle(
        'InvoiceSubtitle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#64748b'),
        alignment=TA_RIGHT,
        spaceAfter=6
    )

    heading_style = ParagraphStyle(
        'Heading',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=8,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )

    normal_style = ParagraphStyle(
        'Normal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#475569')
    )

    bold_style = ParagraphStyle(
        'Bold',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#1e293b'),
        fontName='Helvetica-Bold'
    )

    small_style = ParagraphStyle(
        'Small',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#64748b')
    )

    # Extract data
    company = invoice_data.get('company_details', {})
    user_info = invoice_data.get('user_details', {})
    plan_info = invoice_data.get('plan_details', {})
    invoice_date = invoice_data.get('created_at')
    due_date = invoice_data.get('due_date')
    billing_start = invoice_data.get('billing_period_start')
    billing_end = invoice_data.get('billing_period_end')

    # Format dates
    def format_date(date_val):
        if date_val:
            if hasattr(date_val, 'strftime'):
                return date_val.strftime('%d %b %Y')
            return str(date_val)
        return 'N/A'

    # Header - Invoice title and number
    story.append(Paragraph("INVOICE", title_style))
    story.append(Paragraph(f"Invoice #{invoice_data['invoice_number']}", subtitle_style))
    story.append(Paragraph(f"Issue Date: {format_date(invoice_date)}", subtitle_style))
    story.append(Paragraph(f"Due Date: {format_date(due_date)}", subtitle_style))

    # Status badge
    status = invoice_data.get('status', 'paid').upper()
    status_color = colors.HexColor('#22c55e') if status == 'PAID' else colors.HexColor('#f59e0b')
    story.append(Paragraph(f'<font color="{status_color}"><b>{status}</b></font>', subtitle_style))
    story.append(Spacer(1, 0.3*inch))

    # Company and User info section
    company_address = company.get('address', {})
    company_addr_lines = [company.get('name', 'ReFactorAI')]
    if company_address.get('line1'):
        company_addr_lines.append(company_address['line1'])
    company_addr_lines.append(f"{company_address.get('city', '')}, {company_address.get('state', '')} {company_address.get('zip', '')}")
    company_addr_lines.append(company_address.get('country', 'USA'))
    company_addr_lines = [l for l in company_addr_lines if l and l.strip()]

    user_address = user_info.get('address', {})
    user_addr_lines = []
    if user_address.get('line1'):
        user_addr_lines.append(user_address['line1'])
    city_line = ', '.join(filter(None, [user_address.get('city', ''), user_address.get('state', ''), user_address.get('zip', '')]))
    if city_line:
        user_addr_lines.append(city_line)
    if user_address.get('country'):
        user_addr_lines.append(user_address['country'])

    contact_info = []
    company_contact = company.get('contact', {})
    if company_contact.get('email'):
        contact_info.append(Paragraph(f"Email: {company_contact['email']}", normal_style))
    if company_contact.get('phone'):
        contact_info.append(Paragraph(f"Phone: {company_contact['phone']}", normal_style))
    if company_contact.get('website'):
        contact_info.append(Paragraph(f"Website: {company_contact['website']}", normal_style))

    # Build from/to section
    from_to_data = []
    max_rows = max(len(company_addr_lines) + len(contact_info) + 2, len([user_info.get('name', '')] + [user_info.get('email', '')] + user_addr_lines))

    # From (Company) column
    from_col = [Paragraph("<b>From:</b>", bold_style)]
    from_col.append(Paragraph(company.get('name', 'ReFactorAI'), bold_style))
    for line in company_addr_lines[1:]:
        from_col.append(Paragraph(line, normal_style))
    from_col.append(Spacer(1, 0.05*inch))
    from_col.extend(contact_info)

    # To (User) column
    to_col = [Paragraph("<b>Bill To:</b>", bold_style)]
    user_id = user_info.get('user_id', user_info.get('_id', 'N/A'))
    to_col.append(Paragraph(str(user_id), bold_style))

    # Pad to equal length
    while len(from_col) < max_rows:
        from_col.append(Paragraph('', normal_style))
    while len(to_col) < max_rows:
        to_col.append(Paragraph('', normal_style))

    from_to_table = Table([list(pair) for pair in zip(from_col, to_col)], colWidths=[3.2*inch, 3.2*inch])
    from_to_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(from_to_table)
    story.append(Spacer(1, 0.4*inch))

    # Billing Period
    if billing_start or billing_end:
        story.append(Paragraph(
            f"<b>Billing Period:</b> {format_date(billing_start)} to {format_date(billing_end)}",
            normal_style
        ))
        story.append(Spacer(1, 0.2*inch))

    # Line items
    line_items_data = [
        [Paragraph("<b>Description</b>", bold_style), Paragraph("<b>Amount</b>", bold_style)]
    ]

    # Main subscription item
    plan_name = plan_info.get('name', 'Subscription')
    line_items_data.append([
        Paragraph(f"{plan_name} Subscription", normal_style),
        Paragraph(f"{invoice_data['currency']} {invoice_data['amount']:.2f}", normal_style)
    ])

    # Add features as sub-items
    features = plan_info.get('features', [])
    if features:
        for feature in features[:4]:  # Limit to 4 features
            line_items_data.append([
                Paragraph(f"  • {feature}", small_style),
                Paragraph('', small_style)
            ])
        if len(features) > 4:
            line_items_data.append([
                Paragraph(f"  ... and {len(features) - 4} more features", small_style),
                Paragraph('', small_style)
            ])

    line_items_table = Table(line_items_data, colWidths=[4.5*inch, 1.5*inch])
    line_items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1e293b')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#475569')),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(line_items_table)
    story.append(Spacer(1, 0.2*inch))

    # Summary section
    summary_data = [
        ['Subtotal', f"{invoice_data['currency']} {invoice_data['amount']:.2f}"],
        ['Tax', f"{invoice_data['currency']} {invoice_data['tax']:.2f}"],
        ['Total', f"{invoice_data['currency']} {invoice_data['total']:.2f}"]
    ]

    summary_table = Table(summary_data, colWidths=[4.5*inch, 1.5*inch])
    summary_table.setStyle(TableStyle([
        ('TEXTCOLOR', (0, 0), (-1, -2), colors.HexColor('#64748b')),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#2563eb')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 13),
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LINEABOVE', (0, -1), (-1, -1), 2, colors.HexColor('#2563eb')),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 0.4*inch))

    # Payment info
    payment_method = invoice_data.get('payment_method', 'Credit Card')
    story.append(Paragraph(f"<b>Payment Method:</b> {payment_method}", normal_style))

    payment_date = invoice_data.get('payment_date')
    if payment_date:
        story.append(Paragraph(f"<b>Paid On:</b> {format_date(payment_date)}", normal_style))
    story.append(Spacer(1, 0.3*inch))

    # Footer section
    story.append(Paragraph('<font color="#cbd5e1">' + '_' * 90 + '</font>', ParagraphStyle(
        'Divider',
        parent=styles['Normal'],
        alignment=TA_CENTER
    )))
    story.append(Spacer(1, 0.15*inch))

    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#64748b'),
        alignment=TA_CENTER
    )

    story.append(Paragraph("Thank you for your business!", ParagraphStyle(
        'ThankYou',
        parent=footer_style,
        fontName='Helvetica-Bold',
        fontSize=11,
        textColor=colors.HexColor('#1e293b')
    )))
    story.append(Spacer(1, 0.08*inch))

    company_footer = company.get('contact', {})
    story.append(Paragraph(
        f"For questions, contact us at {company_footer.get('email', 'support@refactorai.com')}",
        footer_style
    ))
    story.append(Paragraph(
        f"{company_footer.get('website', 'https://refactorai.com')}",
        footer_style
    ))
    story.append(Spacer(1, 0.1*inch))

    legal_style = ParagraphStyle(
        'Legal',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.HexColor('#94a3b8'),
        alignment=TA_CENTER
    )
    story.append(Paragraph(
        f"This is a computer-generated invoice. {company.get('legal_name', company.get('name', 'ReFactorAI'))}.",
        legal_style
    ))

    # Build PDF
    doc.build(story)

    # Return absolute path for database storage
    return os.path.abspath(file_path)


def generate_review_report_pdf(review_data, user_data):
    """
    Generate a code review report PDF

    Args:
        review_data: Dictionary containing review results
        user_data: User data for the report header

    Returns:
        str: Path to the generated PDF file
    """
    # Create reports directory if it doesn't exist
    reports_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'reports')
    os.makedirs(reports_dir, exist_ok=True)

    # Generate file path
    filename = f"review_{review_data.get('id', 'unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    file_path = os.path.join(reports_dir, filename)

    # Create PDF document
    doc = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )

    # Build story
    story = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#2563eb'),
        spaceAfter=20
    )

    heading_style = ParagraphStyle(
        'Heading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=10
    )

    normal_style = ParagraphStyle(
        'Normal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#475569')
    )

    # Title
    story.append(Paragraph("Code Review Report", title_style))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y at %H:%M')}", normal_style))
    story.append(Spacer(1, 0.3*inch))

    # Scorecard section
    scorecard = review_data.get('scorecard', {})
    if scorecard:
        story.append(Paragraph("Overall Score", heading_style))

        score_data = [
            ['Metric', 'Score'],
            ['Code Quality', f"{scorecard.get('code_quality', 0)}/100"],
            ['Security', f"{scorecard.get('security', scorecard.get('security_score', 0))}/100"],
            ['Performance', f"{scorecard.get('performance', scorecard.get('performance_score', 0))}/100"],
            ['Maintainability', f"{scorecard.get('maintainability', 0)}/100"],
            ['Overall', f"{scorecard.get('overall_score', 0)}/100"]
        ]

        score_table = Table(score_data, colWidths=[3*inch, 2*inch])
        score_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ]))
        story.append(score_table)
        story.append(Spacer(1, 0.3*inch))

    # Bugs section
    bugs = review_data.get('bugs', [])
    if bugs:
        story.append(Paragraph("Issues Found", heading_style))

        for bug in bugs[:10]:  # Limit to 10 issues
            severity_colors = {
                'low': colors.HexColor('#22c55e'),
                'medium': colors.HexColor('#eab308'),
                'high': colors.HexColor('#f97316'),
                'critical': colors.HexColor('#ef4444')
            }
            severity = bug.get('severity', 'low')
            story.append(Paragraph(
                f"[{severity.upper()}] Line {bug.get('line_number', '?')}: {bug.get('description', 'No description')}",
                normal_style
            ))
            if bug.get('suggestion'):
                story.append(Paragraph(
                    f"Suggestion: {bug['suggestion']}",
                    ParagraphStyle('Suggestion', parent=normal_style, leftIndent=20)
                ))
            story.append(Spacer(1, 0.1*inch))

    # Suggestions section
    suggestions = review_data.get('suggestions', [])
    if suggestions:
        story.append(Paragraph("Suggestions", heading_style))

        for suggestion in suggestions[:5]:  # Limit to 5 suggestions
            story.append(Paragraph(
                f"• {suggestion.get('suggestion', 'No suggestion')}",
                normal_style
            ))
            story.append(Spacer(1, 0.1*inch))

    # Build PDF
    doc.build(story)

    return file_path
