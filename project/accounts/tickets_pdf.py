"""PDF e-biletów: dostęp tylko dla właściciela opłaconej aktywnej rezerwacji."""
from io import BytesIO
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404
from django.core import signing
from django.urls import reverse
from urllib.parse import quote
from django.conf import settings
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from .models import Rezerwacja, Payment
from xml.sax.saxutils import escape
import qrcode

@login_required
def download_ticket_pdf(request, booking_id):
    return _ticket_pdf_response(request, booking_id, download=True)


@login_required
def print_ticket_pdf(request, booking_id):
    """Otwiera identyczny PDF w przeglądarce do wydruku, zamiast pobierać plik."""
    return _ticket_pdf_response(request, booking_id, download=False)


def _ticket_pdf_response(request, booking_id, *, download):
    booking = get_object_or_404(Rezerwacja.objects.select_related('seans__film', 'seans__sala').prefetch_related('miejsca__miejsce'), pk=booking_id, user=request.user)
    payment = Payment.objects.filter(booking=booking).first()
    if not payment or booking.status != 'ACTIVE':
        raise Http404('Brak aktywnego opłaconego biletu.')
    token = signing.dumps({'booking': booking.pk, 'payment': payment.pk}, salt='kinomania-ticket-v1')
    verify_url = request.build_absolute_uri(reverse('verify_ticket') + '?token=' + quote(token))
    qr = qrcode.make(verify_url)
    qr_buffer = BytesIO(); qr.save(qr_buffer, format='PNG'); qr_buffer.seek(0)
    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    if __import__('os').path.exists(font_path):
        pdfmetrics.registerFont(TTFont('KinoUnicode', font_path)); font='KinoUnicode'
    else:
        windows_font = 'C:/Windows/Fonts/arial.ttf'
        if __import__('os').path.exists(windows_font):
            pdfmetrics.registerFont(TTFont('KinoUnicode', windows_font)); font='KinoUnicode'
        else: font='Helvetica'
    styles = getSampleStyleSheet()
    green = colors.HexColor('#087e4d')
    heading = ParagraphStyle('KMHeading422', parent=styles['Title'], fontName=font, fontSize=24, leading=30, textColor=colors.HexColor('#13271d'), alignment=TA_LEFT)
    subheading = ParagraphStyle('KMSub422', parent=styles['Normal'], fontName=font, fontSize=11, leading=16, textColor=green)
    body = ParagraphStyle('KMBody422', parent=styles['Normal'], fontName=font, fontSize=10, leading=15, textColor=colors.HexColor('#17261e'))
    label = ParagraphStyle('KMLabel422', parent=body, fontSize=9, textColor=colors.HexColor('#587065'))
    small = ParagraphStyle('KMSmall422', parent=body, fontSize=8, leading=12)
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=52, bottomMargin=42, title=f'KinoMania - bilet {booking.pk}')
    seats = ', '.join(str(x.miejsce) for x in booking.miejsca.all()) or '-'
    details = [('Data', str(booking.seans.date)), ('Godzina', booking.seans.time.strftime('%H:%M')), ('Sala', str(booking.seans.sala)), ('Miejsca', seats)]
    if getattr(booking, 'benefit_id', None):
        benefit = booking.benefit
        if benefit:
            details += [('Rodzaj biletu', str(benefit.get_ticket_type_display())), ('Punkty KinoMania+', '+' + str(benefit.points_earned))]
    details += [('Kwota opłacona (DEMO)', f'{payment.amount} zł'), ('Numer transakcji', str(payment.reference))]
    detail_rows = [[Paragraph(escape(k),label), Paragraph(escape(v),body)] for k,v in details]
    details_table = Table(detail_rows, colWidths=[130,160], hAlign='LEFT')
    details_table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LINEBELOW',(0,0),(-1,-1),.35,colors.HexColor('#d3e1d9')),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
    left = [Paragraph('SZCZEGÓŁY SEANSU',subheading),Spacer(1,9),Paragraph('REZERWACJA #' + str(booking.pk),small),Spacer(1,12),Paragraph(escape(str(booking.seans.film.title)),heading),Spacer(1,14),details_table]
    right = [Paragraph('TWÓJ KOD WEJŚCIOWY',subheading),Spacer(1,12),Image(qr_buffer,width=160,height=160,hAlign='CENTER'),Spacer(1,12),Paragraph('Bilet aktywny',subheading),Spacer(1,9),Paragraph('Gotowy do okazania przy wejściu. Pokaż kod obsłudze kina.',small)]
    from reportlab.platypus import KeepTogether
    from reportlab.lib.enums import TA_CENTER
    card = Table([[left,right]],colWidths=[315,185],hAlign='CENTER')
    card.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(0,0),colors.HexColor('#f5faf7')),('BOX',(0,0),(-1,-1),.8,colors.HexColor('#7cb99a')),('LINEBEFORE',(1,0),(1,0),.7,colors.HexColor('#b9d9c6')),('LEFTPADDING',(0,0),(-1,-1),14),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),18),('BOTTOMPADDING',(0,0),(-1,-1),18)]))
    story = [Paragraph('KINO<span color="#008b55">MANIA</span>',heading),Spacer(1,4),Paragraph('WIĘCEJ NIŻ KINO · PREMIUM E-TICKET',small),Spacer(1,30),Paragraph('CYFROWY BILET / KINOMANIA PREMIUM',subheading),Spacer(1,9),Paragraph('Twój wieczór. <font color="#008b55">Twój bilet.</font>',heading),Spacer(1,25),card]
    doc.build(story)
    response=HttpResponse(buffer.getvalue(),content_type='application/pdf')
    disposition = 'attachment' if download else 'inline'
    response['Content-Disposition'] = f'{disposition}; filename="KinoMania_bilet_{booking.pk}.pdf"'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
