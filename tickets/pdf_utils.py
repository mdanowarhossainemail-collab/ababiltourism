from io import BytesIO

from django.http import HttpResponse
from django.template.loader import render_to_string
from xhtml2pdf import pisa


def render_to_pdf(template_src, context_dict, filename="document.pdf", as_attachment=False):
    html = render_to_string(template_src, context_dict)
    result = BytesIO()
    pisa_status = pisa.CreatePDF(BytesIO(html.encode("UTF-8")), dest=result)
    if pisa_status.err:
        return HttpResponse("PDF generation failed", status=500)
    response = HttpResponse(result.getvalue(), content_type="application/pdf")
    disposition = "attachment" if as_attachment else "inline"
    response["Content-Disposition"] = f'{disposition}; filename="{filename}"'
    return response
