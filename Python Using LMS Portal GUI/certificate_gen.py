import os
from PIL import Image, ImageDraw, ImageFont


def generate_certificate_file(student_name, student_code, course_name, batch_name, cert_code, percentage, issued_date):
    os.makedirs("issued_certificates", exist_ok=True)
    out_path = os.path.join("issued_certificates", f"{cert_code}.png")

    width, height = 1400, 990
    img = Image.new("RGB", (width, height), color="#ffffff")
    draw = ImageDraw.Draw(img)

    draw.rectangle([25, 25, width - 25, height - 25], outline="#1b5e20", width=12)
    draw.rectangle([45, 45, width - 45, height - 45], outline="#4CAF50", width=4)
    draw.rectangle([58, 58, width - 58, height - 58], outline="#c8a951", width=2)

    try:
        font_academy = ImageFont.truetype("arialbd.ttf", 48)
        font_title = ImageFont.truetype("timesbd.ttf", 60)
        font_sub = ImageFont.truetype("arial.ttf", 25)
        font_name = ImageFont.truetype("timesbd.ttf", 54)
        font_course = ImageFont.truetype("arialbd.ttf", 28)
        font_body = ImageFont.truetype("arial.ttf", 24)
        font_meta = ImageFont.truetype("arialbd.ttf", 20)
    except IOError:
        font_academy = font_title = font_sub = font_name = font_course = font_body = font_meta = ImageFont.load_default()

    def draw_centered(y, text, font, fill):
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        draw.text(((width - text_w) // 2, y), text, font=font, fill=fill)

    draw_centered(105, "LAGVIORA ACADEMY", font_academy, "#1b5e20")
    draw_centered(170, "Skill-Based Learning & Professional Certification", font_sub, "#555555")
    draw.line([(320, 220), (1080, 220)], fill="#4CAF50", width=3)

    draw_centered(255, "CERTIFICATE OF COMPLETION", font_title, "#2c3e50")
    draw_centered(350, "This is proudly presented to", font_sub, "#444444")

    draw_centered(405, student_name.upper(), font_name, "#1b5e20")
    draw.line([(350, 480), (1050, 480)], fill="#c8a951", width=3)

    draw_centered(510, f"Student ID: {student_code}  |  Batch: {batch_name}", font_meta, "#333333")
    draw_centered(560, "For successfully completing the course", font_body, "#333333")
    draw_centered(605, f"{course_name.upper()}", font_course, "#0d47a1")
    draw_centered(655, f"and passing the Lagviora Academy Assessment with {percentage}% marks.", font_body, "#1b5e20")

    draw.line([(160, 815), (460, 815)], fill="#333333", width=2)
    draw.text((215, 830), "Authorized Signatory", font=font_meta, fill="#2c3e50")
    draw.text((230, 860), "Lagviora Academy", font=font_body, fill="#555555")

    draw.line([(940, 815), (1240, 815)], fill="#333333", width=2)
    draw.text((995, 830), f"Issued Date: {issued_date}", font=font_meta, fill="#2c3e50")
    draw.text((965, 860), f"Cert ID: {cert_code}", font=font_meta, fill="#1b5e20")

    img.save(out_path, "PNG")
    return out_path