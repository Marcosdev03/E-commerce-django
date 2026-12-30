"""Geração de capas editoriais originais para o catálogo de demonstração."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


CORES = [
    ("#E7F0EA", "#AFC8B3", "#2C5B42"),
    ("#F2EDE3", "#D9C5A1", "#754E34"),
    ("#F4E8E3", "#E3AA96", "#75483D"),
    ("#EDE9F2", "#BFB3D4", "#53486E"),
    ("#E5EEF2", "#A9C6D1", "#36576A"),
    ("#F0EDE0", "#D1C488", "#655A33"),
    ("#F1E8EC", "#D6ADBA", "#774C5A"),
    ("#E9ECE5", "#BCC9AF", "#52634A"),
    ("#EBE8E3", "#C6BAA7", "#615542"),
    ("#E7E9F2", "#B1BBDD", "#434E74"),
]

def fonte(tamanho, negrito=False):
    caminho = Path("C:/Windows/Fonts") / ("segoeuib.ttf" if negrito else "segoeui.ttf")
    try:
        return ImageFont.truetype(str(caminho), tamanho)
    except OSError:
        return ImageFont.load_default()


def gerar_capa(caminho, nome, categoria, tipo, indice, substituir=False):
    """Cria uma ilustração quadrada local, com composição e paleta consistentes."""
    if caminho.exists() and not substituir:
        return

    fundo, claro, escuro = CORES[(indice - 1) % len(CORES)]
    imagem = Image.new("RGB", (720, 720), fundo)
    d = ImageDraw.Draw(imagem)

    # Grão visual suave e áreas de cor para um acabamento editorial.
    d.ellipse((443, -116, 838, 279), fill=claro)
    d.ellipse((-155, 496, 180, 831), fill="#F4F2EB")
    d.rounded_rectangle((50, 42, 670, 678), radius=33, fill="#F8F7F2")
    d.rounded_rectangle((77, 70, 643, 582), radius=24, fill=fundo)
    d.ellipse((146, 145, 570, 553), fill=claro)
    d.ellipse((195, 485, 520, 530), fill="#D9DED4")

    def caixa(x1, y1, x2, y2, cor=escuro, raio=18, contorno=None, largura=2):
        d.rounded_rectangle((x1, y1, x2, y2), radius=raio, fill=cor, outline=contorno, width=largura)

    def linha(pontos, cor=escuro, largura=8):
        d.line(pontos, fill=cor, width=largura, joint="curve")

    # Geometria reconhecível conforme o tipo de produto.
    if tipo in {"phone", "tablet", "handheld", "calculator"}:
        w, h = (230, 265) if tipo in {"phone", "calculator"} else (315, 245)
        x, y = (245, 182) if w == 230 else (205, 190)
        caixa(x, y, x+w, y+h, "#FEFDF9", 30, escuro, 8)
        caixa(x+13, y+16, x+w-13, y+h-29, claro, 19)
        if tipo == "phone":
            d.ellipse((x+104, y+h-18, x+127, y+h-10), fill=escuro)
            d.ellipse((x+w//2-5, y+7, x+w//2+5, y+17), fill=escuro)
        elif tipo == "calculator":
            for r in range(3):
                for c in range(3):
                    d.ellipse((x+35+c*54, y+95+r*42, x+58+c*54, y+118+r*42), fill=escuro)
        elif tipo == "handheld":
            d.ellipse((x+32, y+89, x+67, y+124), fill=escuro)
            linha([(x+47, y+84), (x+47, y+129)], "#FEFDF9", 5)
            linha([(x+25, y+106), (x+90, y+106)], "#FEFDF9", 5)
            d.ellipse((x+w-74, y+89, x+w-39, y+124), fill="#E88468")
        else:
            d.ellipse((x+w//2-22, y+h-22, x+w//2+22, y+h-13), fill=escuro)
            caixa(x+w*.28, y+h*.31, x+w*.72, y+h*.57, "#F8F7F2", 4)
    elif tipo in {"laptop", "monitor"}:
        caixa(177, 174, 543, 421, "#273D33", 18)
        caixa(190, 187, 530, 405, claro, 9)
        d.polygon([(150, 421), (570, 421), (531, 456), (188, 456)], fill="#66756A")
        d.rounded_rectangle((315, 427, 405, 438), radius=5, fill="#D6D9D1")
    elif tipo in {"earbuds", "headphones"}:
        d.arc((224, 184, 495, 448), 180, 360, fill=escuro, width=25)
        caixa(220, 310, 278, 423, escuro, 24)
        caixa(442, 310, 500, 423, escuro, 24)
        if tipo == "earbuds":
            d.ellipse((272, 329, 327, 390), fill="#FEFDF9")
            d.ellipse((397, 329, 452, 390), fill="#FEFDF9")
            d.ellipse((286, 342, 313, 368), fill=claro)
            d.ellipse((411, 342, 438, 368), fill=claro)
    elif tipo in {"watch"}:
        caixa(296, 157, 424, 474, "#B89068", 36)
        caixa(231, 238, 489, 400, "#FEFDF9", 40, escuro, 8)
        d.ellipse((282, 285, 438, 441), fill=escuro)
        linha([(360, 362), (360, 315)], "#FEFDF9", 7)
        linha([(360, 362), (397, 378)], "#FEFDF9", 7)
    elif tipo in {"keyboard"}:
        caixa(171, 264, 549, 397, "#39473D", 17)
        for row in range(3):
            for col in range(9):
                caixa(190+col*38, 280+row*34, 218+col*38, 304+row*34, "#E5EADF", 5)
        caixa(247, 386, 474, 402, "#C0CAB9", 7)
    elif tipo in {"mouse"}:
        d.ellipse((269, 190, 451, 464), fill="#FEFDF9", outline=escuro, width=7)
        linha([(360, 203), (360, 305)], escuro, 5)
        d.ellipse((352, 224, 368, 251), fill=claro)
    elif tipo in {"speaker", "powerbank"}:
        caixa(259, 173, 461, 461, escuro if tipo == "speaker" else "#F9F8F3", 28, escuro, 7)
        if tipo == "speaker":
            d.ellipse((294, 209, 426, 341), fill="#9FBAA3")
            d.ellipse((318, 233, 402, 317), fill="#344C3A")
            d.ellipse((328, 357, 392, 421), fill=claro)
        else:
            caixa(295, 222, 425, 248, claro, 9)
            d.ellipse((310, 380, 330, 400), fill="#79A681")
            d.ellipse((351, 380, 371, 400), fill="#D4846B")
            d.ellipse((392, 380, 412, 400), fill=escuro)
    elif tipo in {"airfryer", "coffee", "blender", "pot", "kettle", "vacuum"}:
        if tipo == "blender":
            caixa(260, 171, 460, 243, escuro, 16)
            d.polygon([(278, 245), (442, 245), (417, 392), (303, 392)], fill="#DCE5D9", outline=escuro)
            caixa(301, 388, 419, 439, escuro, 12)
        elif tipo == "kettle":
            d.ellipse((270, 226, 449, 436), fill="#FEFDF9", outline=escuro, width=7)
            d.polygon([(291, 240), (360, 183), (431, 240)], fill=escuro)
            d.arc((408, 260, 491, 377), 255, 105, fill=escuro, width=18)
            caixa(316, 208, 403, 226, "#D1B480", 8)
        elif tipo == "pot":
            caixa(231, 280, 489, 418, "#FBFAF6", 24, escuro, 7)
            caixa(261, 251, 459, 277, "#D2BA91", 10)
            linha([(215, 315), (235, 315)], escuro, 10)
            linha([(485, 315), (505, 315)], escuro, 10)
            d.ellipse((346, 232, 374, 252), fill=escuro)
        elif tipo == "vacuum":
            caixa(275, 211, 436, 345, "#FEFDF9", 47, escuro, 7)
            d.ellipse((316, 253, 397, 334), fill=claro)
            linha([(410, 294), (466, 331), (457, 407)], escuro, 15)
            d.ellipse((431, 394, 484, 446), fill=escuro)
        else:
            caixa(245, 201, 475, 440, escuro if tipo == "airfryer" else "#FEFDF9", 28, escuro, 7)
            if tipo == "airfryer":
                caixa(279, 268, 441, 392, "#D9E4D7", 22, "#739078", 4)
                d.ellipse((344, 220, 376, 252), fill="#D7C18E")
            else:
                d.polygon([(277, 281), (443, 281), (425, 444), (295, 444)], fill="#FEFDF9", outline=escuro)
                caixa(270, 257, 450, 282, "#605646", 7)
                d.arc((424, 306, 489, 405), 260, 100, fill=escuro, width=12)
    elif tipo in {"bottle", "tube", "jar", "jars", "perfume"}:
        if tipo == "jars":
            for x, h in [(253,150), (324,185), (408,137)]:
                caixa(x, 295-h, x+62, 305, "#F8F7F2", 12, escuro, 5)
                caixa(x+5, 284-h, x+57, 302-h, claro, 5)
                caixa(x+8, 241-h, x+54, 275-h, "#DFE5DA", 4)
        else:
            x = 284 if tipo in {"bottle", "perfume"} else 296
            w = 152 if tipo == "bottle" else 128
            top = 205 if tipo == "bottle" else 189
            caixa(x, top+55, x+w, 448, "#FEFDF9", 30 if tipo != "tube" else 22, escuro, 7)
            caixa(x+22, top+33, x+w-22, top+67, "#F7F4ED", 7, escuro, 5)
            caixa(x+39, 318, x+w-39, 354, claro, 5)
            caixa(x+51, 401, x+w-51, 425, escuro, 6)
            if tipo == "perfume":
                caixa(x+38, top+4, x+w-38, top+37, "#CDAF7F", 5)
    elif tipo in {"shirt", "dress"}:
        points = [(298, 199), (254, 221), (211, 318), (261, 337), (280, 298), (280, 464), (440, 464), (440, 298), (459, 337), (509, 318), (466, 221), (422, 199), (396, 226), (324, 226)]
        if tipo == "dress":
            points = [(309, 190), (411, 190), (433, 270), (400, 310), (485, 469), (235, 469), (320, 310), (287, 270)]
        d.polygon(points, fill="#FBFAF5", outline=escuro)
        linha([(360, 230), (360, 441)], "#D8D3C9", 3)
    elif tipo == "pants":
        d.polygon([(275, 199), (445, 199), (431, 459), (368, 459), (360, 316), (352, 459), (287, 459)], fill="#657C87")
        linha([(360, 218), (360, 309)], "#D5C19A", 5)
    elif tipo in {"shoe", "patins"}:
        d.polygon([(250, 285), (338, 285), (367, 359), (474, 381), (491, 424), (239, 424), (221, 386)], fill="#F8F7F2", outline=escuro)
        linha([(278, 322), (343, 344)], "#CCB894", 6)
        if tipo == "patins":
            for x in range(260, 466, 43):
                d.ellipse((x, 421, x+29, 449), fill="#536F78")
    elif tipo in {"backpack"}:
        d.rounded_rectangle((238, 192, 482, 463), radius=64, fill="#637D68", outline=escuro, width=6)
        caixa(273, 316, 447, 417, "#E7E3D7", 20, escuro, 5)
        d.arc((291, 179, 429, 301), 180, 360, fill=escuro, width=9)
        linha([(261, 218), (282, 290)], "#E4E7DA", 7)
        linha([(459, 218), (438, 290)], "#E4E7DA", 7)
    elif tipo == "glasses":
        d.ellipse((205, 272, 341, 386), fill="#728D85", outline=escuro, width=7)
        d.ellipse((379, 272, 515, 386), fill="#728D85", outline=escuro, width=7)
        linha([(338, 309), (383, 309)], escuro, 9)
        linha([(205, 300), (171, 280)], escuro, 8)
        linha([(515, 300), (549, 280)], escuro, 8)
    elif tipo == "wallet":
        caixa(223, 238, 497, 420, "#B98563", 22, escuro, 8)
        linha([(249, 272), (457, 272)], "#E8D4BD", 5)
        for x in (280, 333, 386):
            caixa(x, 300, x+33, 351, "#E4D5BB", 5)
    elif tipo in {"dryer", "trimmer"}:
        if tipo == "dryer":
            caixa(274, 194, 411, 299, escuro, 21)
            caixa(308, 280, 385, 430, "#FBFAF5", 20, escuro, 6)
            caixa(393, 215, 486, 272, "#FBFAF5", 17, escuro, 6)
        else:
            caixa(291, 222, 429, 431, "#FBFAF5", 39, escuro, 7)
            caixa(312, 193, 408, 238, escuro, 12)
            d.ellipse((327, 337, 393, 404), fill=claro)
            caixa(339, 255, 381, 320, escuro, 7)
    elif tipo == "ball":
        d.ellipse((239, 215, 481, 457), fill="#FBFAF5", outline=escuro, width=7)
        d.polygon([(360, 276), (398, 304), (383, 348), (337, 348), (322, 304)], fill=escuro)
        linha([(322, 304), (269, 290), (253, 247)], escuro, 5)
        linha([(398, 304), (450, 290), (467, 247)], escuro, 5)
        linha([(337, 348), (310, 398), (335, 442)], escuro, 5)
        linha([(383, 348), (410, 398), (384, 442)], escuro, 5)
    elif tipo == "bike":
        d.ellipse((186, 271, 350, 435), outline=escuro, width=9)
        d.ellipse((368, 271, 532, 435), outline=escuro, width=9)
        linha([(269, 351), (346, 248), (432, 351), (269, 351)], "#5F8070", 9)
        linha([(346, 248), (390, 248)], escuro, 9)
        linha([(432, 351), (467, 250)], "#5F8070", 9)
        linha([(346, 248), (314, 236)], escuro, 8)
        linha([(456, 248), (488, 248)], escuro, 8)
        d.ellipse((329, 334, 371, 376), fill="#D6B96E", outline=escuro, width=4)
        linha([(282, 222), (329, 222)], escuro, 10)
    elif tipo == "dumbbell":
        linha([(279, 346), (441, 346)], "#A4774E", 25)
        for x, y, w, h in [(229,262,59,166),(279,285,42,121),(399,285,42,121),(432,262,59,166)]:
            d.rounded_rectangle((x,y,x+w,y+h), radius=14, fill="#46564C")
    elif tipo == "mat":
        d.ellipse((255, 210, 460, 456), fill="#6E9580")
        d.ellipse((291, 247, 425, 418), fill="#F0EEE5")
        d.ellipse((317, 274, 399, 391), fill="#6E9580")
    elif tipo in {"tent", "racket", "rope"}:
        if tipo == "tent":
            d.polygon([(193, 446), (358, 192), (527, 446)], fill="#D6A65E", outline=escuro)
            d.polygon([(330, 446), (358, 286), (389, 446)], fill="#486750")
            linha([(358, 192), (358, 447)], "#F7F1E5", 6)
        elif tipo == "racket":
            d.ellipse((260, 170, 460, 405), fill="#F7F4EB", outline=escuro, width=10)
            for v in range(281, 450, 28):
                linha([(v, 201), (v-29, 375)], "#A4B59C", 3)
            for y in range(219, 400, 27):
                linha([(279, y), (443, y+17)], "#A4B59C", 3)
            linha([(334, 390), (388, 493)], "#8A684C", 15)
        else:
            d.arc((235, 186, 485, 465), 20, 318, fill=escuro, width=9)
            caixa(218, 181, 280, 230, "#C39A6B", 13)
            caixa(447, 421, 509, 470, "#C39A6B", 13)
    elif tipo in {"book", "pens"}:
        if tipo == "book":
            caja = [(251, 200, 439, 455)]
            caja2 = [(266, 216, 451, 445)]
            d.rounded_rectangle(caja[0], radius=12, fill="#D08067", outline=escuro, width=5)
            d.rounded_rectangle(caja2[0], radius=10, fill="#FAF8F0", outline="#C8B9A4", width=3)
            linha([(289, 259), (421, 259)], escuro, 5)
            linha([(289, 285), (400, 285)], "#A9B99F", 4)
            linha([(289, 310), (413, 310)], "#A9B99F", 4)
        else:
            cores = ["#4B7054", "#D77D66", "#C5A555", "#697E9B", "#9E7193", "#537D81"]
            for i, cor in enumerate(cores):
                d.rounded_rectangle((225+i*42, 212, 250+i*42, 455), radius=8, fill=cor)
                d.polygon([(225+i*42, 212), (250+i*42, 212), (238+i*42, 180)], fill="#D7C5A4")
    elif tipo in {"lamp"}:
        caixa(316, 421, 408, 445, escuro, 10)
        linha([(361, 421), (361, 290), (431, 238)], escuro, 12)
        d.polygon([(371, 248), (458, 201), (512, 270), (412, 293)], fill="#D6B76B", outline=escuro)
        d.ellipse((325, 263, 403, 341), fill="#F0D990")
    elif tipo in {"blocks", "puzzle"}:
        for row in range(3):
            for col in range(3):
                cor = [escuro, "#DB8A70", "#D4B762", "#718D79"][(row + col + indice) % 4]
                x, y = 244+col*76, 247+row*70
                caixa(x, y, x+66, y+60, cor, 11, "#F6F3EA", 3)
                if tipo == "puzzle":
                    d.ellipse((x+24, y+22, x+42, y+40), fill="#F8F6EF")
    elif tipo == "doll":
        d.ellipse((309, 181, 411, 283), fill="#C98F71")
        d.ellipse((288, 175, 432, 252), fill="#725343")
        d.polygon([(316, 279), (404, 279), (446, 414), (272, 414)], fill="#D28370", outline=escuro)
        linha([(302, 322), (250, 393)], "#C98F71", 20)
        linha([(414, 322), (466, 393)], "#C98F71", 20)
        linha([(320, 415), (310, 469)], "#C98F71", 20)
        linha([(400, 415), (410, 469)], "#C98F71", 20)
        d.ellipse((338, 220, 347, 229), fill=escuro)
        d.ellipse((373, 220, 382, 229), fill=escuro)
    elif tipo == "car":
        d.rounded_rectangle((206, 287, 508, 409), radius=31, fill="#E58468", outline=escuro, width=6)
        d.polygon([(263, 288), (308, 223), (425, 223), (469, 288)], fill="#E58468", outline=escuro)
        d.polygon([(318, 274), (347, 235), (383, 235), (383, 274)], fill="#DBE7E5")
        d.polygon([(396, 235), (419, 235), (447, 274), (396, 274)], fill="#DBE7E5")
        d.ellipse((249, 378, 307, 436), fill="#35473C")
        d.ellipse((411, 378, 469, 436), fill="#35473C")
    elif tipo == "drone":
        linha([(286, 261), (434, 409)], escuro, 12)
        linha([(433, 260), (286, 409)], escuro, 12)
        caixa(321, 296, 398, 373, "#F8F7F1", 18, escuro, 5)
        for x, y in [(220,206), (430,206), (220,420), (430,420)]:
            d.ellipse((x,y,x+94,y+28), outline=escuro, width=7)
            d.ellipse((x+33,y-16,x+62,y+14), fill="#D8816B")
    elif tipo == "petbed":
        d.ellipse((212, 245, 508, 451), fill="#D2B89A", outline=escuro, width=7)
        d.ellipse((255, 276, 464, 422), fill="#F5EEE4")
        d.ellipse((308, 298, 411, 397), fill="#D59B7A")
        d.ellipse((312, 289, 352, 330), fill="#D59B7A")
        d.ellipse((367, 283, 406, 325), fill="#D59B7A")
    elif tipo == "bag":
        caixa(252, 230, 466, 433, "#D2B990", 14, escuro, 6)
        linha([(278, 242), (278, 221), (438, 221), (438, 242)], escuro, 8)
        d.ellipse((310, 300, 328, 318), fill="#8B6E4C")
        d.ellipse((359, 320, 377, 338), fill="#8B6E4C")
        d.ellipse((405, 294, 423, 312), fill="#8B6E4C")
    elif tipo == "box":
        caixa(229, 255, 491, 430, "#C7B68F", 16, escuro, 7)
        caixa(275, 213, 445, 263, "#8B7758", 13)
        linha([(270, 322), (450, 322)], "#E8DFCC", 5)
        d.ellipse((336, 340, 384, 389), fill="#758D73")
    elif tipo == "drill":
        caixa(271, 201, 423, 333, "#E5B756", 23, escuro, 7)
        d.polygon([(407, 224), (489, 246), (482, 278), (412, 273)], fill="#78877A", outline=escuro)
        d.polygon([(309, 319), (370, 326), (351, 449), (303, 443)], fill=escuro)
        caixa(296, 433, 361, 455, "#809187", 8)
        caixa(261, 244, 282, 277, "#D98168", 7)
    elif tipo == "tools":
        linha([(265, 247), (463, 445)], "#799483", 30)
        linha([(455, 247), (270, 443)], "#AF8960", 30)
        d.ellipse((234, 218, 303, 278), fill="#799483", outline=escuro, width=4)
        d.ellipse((426, 218, 488, 278), fill="#AF8960", outline=escuro, width=4)
    elif tipo == "controller":
        d.rounded_rectangle((219, 248, 501, 407), radius=72, fill="#3A4A40", outline=escuro, width=7)
        d.ellipse((267, 299, 323, 355), fill="#DCE3D8")
        linha([(295, 307), (295, 348)], escuro, 8)
        linha([(275, 328), (315, 328)], escuro, 8)
        d.ellipse((414, 300, 436, 322), fill="#D88168")
        d.ellipse((451, 339, 473, 361), fill="#D6B458")
    elif tipo == "chair":
        caixa(268, 172, 452, 335, "#527862", 45, escuro, 7)
        caixa(249, 313, 471, 359, "#527862", 15, escuro, 6)
        linha([(361, 358), (361, 438)], escuro, 12)
        linha([(276, 454), (446, 454)], escuro, 10)
        linha([(361, 431), (281, 480)], escuro, 8)
        linha([(361, 431), (441, 480)], escuro, 8)
    elif tipo == "wheel":
        d.ellipse((232, 194, 488, 450), outline=escuro, width=20)
        d.ellipse((294, 256, 426, 388), outline="#65796A", width=8)
        linha([(361, 204), (361, 319)], escuro, 10)
        linha([(241, 321), (322, 321)], escuro, 10)
        linha([(479, 321), (400, 321)], escuro, 10)
        d.ellipse((335, 295, 387, 347), fill="#DBDCD3")

    # Assinatura da categoria, título legível e código de demonstração.
    d.text((100, 101), categoria.upper(), fill=escuro, font=fonte(14, True))
    d.text((104, 600), "LOJA TECH  /  SELEÇÃO", fill=escuro, font=fonte(12, True))
    nome_font = fonte(19, True)
    nome_curto = nome if len(nome) <= 38 else nome[:35].rstrip() + "..."
    d.text((104, 623), nome_curto, fill="#334239", font=nome_font)

    caminho.parent.mkdir(parents=True, exist_ok=True)
    imagem.save(caminho, "JPEG", quality=91, optimize=True)
