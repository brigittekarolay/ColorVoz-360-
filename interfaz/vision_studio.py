"""Componentes interactivos de Vision Studio."""
import colorsys
import random
from PySide6.QtCore import Qt, Signal, QRectF, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QConicalGradient, QBrush, QFont, QImage, QPixmap
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGridLayout, QComboBox, QProgressBar
from funciones.reconocimiento_color import identificar_color

class ColorWheel(QWidget):
    selected = Signal(tuple)
    def __init__(self):
        super().__init__(); self.setMinimumSize(220,220); self.hue=.72; self.angle=0; self.timer=QTimer(self); self.timer.timeout.connect(self.animate); self.timer.start(80)
        self.setAccessibleName('Rueda cromática interactiva'); self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    def animate(self):
        self.angle=(self.angle+1)%360; self.update()
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=min(self.width(),self.height())/2-18; x=self.width()/2; y=self.height()/2
        g=QConicalGradient(x,y,self.angle)
        for i in range(13): g.setColorAt(i/12,QColor.fromHsvF(i%12/12, .8, .98))
        p.setPen(QPen(QBrush(g),24)); p.drawEllipse(QRectF(x-r,y-r,2*r,2*r))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor.fromHsvF(self.hue,.8,.98)); p.drawEllipse(QRectF(x-r*.62,y-r*.62,r*1.24,r*1.24))
    def choose(self,h):
        self.hue=h%1; self.update(); self.selected.emit(tuple(round(v*255) for v in colorsys.hsv_to_rgb(self.hue,.8,.98)))
    def mousePressEvent(self,e):
        import math
        self.choose(math.atan2(self.height()/2-e.position().y(),e.position().x()-self.width()/2)/(2*math.pi)-self.angle/360)
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key.Key_Left,Qt.Key.Key_Right): self.choose(self.hue+(.025 if e.key()==Qt.Key.Key_Right else -.025))
        else: super().keyPressEvent(e)

from datetime import datetime
from time import monotonic
from uuid import uuid4
from PySide6.QtWidgets import QFileDialog, QStackedWidget, QFrame, QLineEdit, QMessageBox
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrinter
import html

class VisionExercise(QWidget):
    GROUPS = {
        'Rojo / verde': [('#A75D58','#8B7654'),('#758A56','#A47857'),('#AD6464','#A17B63'),('#638C77','#818A60')],
        'Azul / amarillo': [('#7384B0','#668C9B'),('#567BA0','#578D80'),('#B4A35A','#9CB26A'),('#698DB0','#729AA2')],
        'Tonos mixtos': [('#B6788F','#99839C'),('#7D6AB2','#657BB0'),('#C58D70','#B59B72'),('#9B7699','#857EAC')]
    }
    def __init__(self):
        super().__init__(); self.rng=random.Random(); self.results=[]
        l=QVBoxLayout(self); l.setSpacing(16)
        self.person=QLineEdit(); self.person.setPlaceholderText('Nombre del participante (opcional)'); l.addWidget(self.person)
        self.age=QLineEdit(); self.age.setPlaceholderText('Edad (opcional)'); l.addWidget(self.age)
        self.pages=QStackedWidget(); l.addWidget(self.pages)
        intro=QWidget(); il=QVBoxLayout(intro); title=QLabel('Laboratorio cromático / 24 ejercicios'); title.setStyleSheet('font-size:30px;font-weight:700'); il.addWidget(title)
        note=QLabel('Ejercicio experimental, no validado. Usa iluminación uniforme, desactiva filtros y responde sin ayuda. No es una prueba Ishihara oficial ni mide gravedad clínica.'); note.setWordWrap(True); il.addWidget(note)
        start=QPushButton('Iniciar evaluación'); start.setObjectName('primary'); start.clicked.connect(self.restart); il.addWidget(start); self.pages.addWidget(intro)
        test=QWidget(); t=QVBoxLayout(test); self.status=QLabel(); t.addWidget(self.status)
        self.progress=QProgressBar(); self.progress.setRange(0,24); t.addWidget(self.progress)
        self.plate=QLabel(); self.plate.setAlignment(Qt.AlignmentFlag.AlignCenter); t.addWidget(self.plate)
        self.instruction=QLabel('¿Qué número observas en la lámina?'); t.addWidget(self.instruction)
        self.entry=QLineEdit(); self.entry.setPlaceholderText('Escribe el número'); t.addWidget(self.entry); self.entry.returnPressed.connect(self.submit)
        submit=QPushButton('Confirmar respuesta'); submit.setObjectName('primary'); submit.clicked.connect(self.submit); t.addWidget(submit)
        skip=QPushButton('No distingo ningún número'); skip.clicked.connect(lambda:self.answer(None)); t.addWidget(skip)
        self.pages.addWidget(test)
        report=QWidget(); self.report_layout=QVBoxLayout(report); self.pages.addWidget(report)
    def restart(self):
        self.results=[]; self.answers=[]; self.started=monotonic(); self.report_id=uuid4().hex[:10].upper(); self.index=0; self.order=[(g,a,b) for g,pairs in self.GROUPS.items() for a,b in pairs]; self.rng.shuffle(self.order); self.order += [("Discriminación", "#A75D58", "#8B7654")]*6 + [("Igualación", "#7384B0", "#668C9B")]*6; self.pages.setCurrentIndex(1); self.next()
    def next(self):
        self.progress.setValue(self.index)
        if self.index==len(self.order): self.show_report(); return
        group,a,b=self.order[self.index]; self.status.setText(f'EJERCICIO {self.index+1:02d} / 24'); self.target=self.rng.randrange(10,100)
        self.instruction.setText('¿Qué número observas en la lámina?')
        if group in ('Discriminación','Igualación'):
            img=QImage(320,320,QImage.Format.Format_RGB32); img.fill(QColor('#F2F2F2')); painter=QPainter(img); painter.setRenderHint(QPainter.RenderHint.Antialiasing); self.target=self.rng.randint(1,4)
            self.instruction.setText('¿Qué muestra es diferente? Escribe 1–4.' if group=='Discriminación' else '¿Qué muestra coincide con la superior? Escribe 1–4.')
            if group=='Igualación': painter.fillRect(120,20,80,65,QColor(b))
            for i in range(4):
                x=25+(i%2)*150; y=100+(i//2)*105; painter.fillRect(x,y,120,75,QColor(b if i+1==self.target else a)); painter.setPen(QColor('black')); painter.drawText(x+50,y+93,str(i+1))
            painter.end(); self.plate.setPixmap(QPixmap.fromImage(img)); self.entry.clear(); self.entry.setFocus(); return
        size=320; mask=QImage(size,size,QImage.Format.Format_RGB32); mask.fill(QColor('black')); painter=QPainter(mask); painter.setPen(QColor('white')); painter.setFont(QFont('Arial',100,QFont.Weight.Bold)); painter.drawText(mask.rect(),Qt.AlignmentFlag.AlignCenter,str(self.target)); painter.end()
        img=QImage(size,size,QImage.Format.Format_RGB32); img.fill(QColor('#F2F2F2')); painter=QPainter(img); painter.setRenderHint(QPainter.RenderHint.Antialiasing); painter.setPen(Qt.PenStyle.NoPen)
        for y in range(10,310,10):
            for x in range(10,310,10):
                xx=x+self.rng.randint(-2,2); yy=y+self.rng.randint(-2,2)
                if (xx-160)**2+(yy-160)**2>145**2: continue
                base=QColor(b if mask.pixelColor(xx,yy).red()>128 else a); base=base.lighter(self.rng.randint(85,115)); painter.setBrush(base); r=self.rng.uniform(3,4.8); painter.drawEllipse(QRectF(xx-r,yy-r,2*r,2*r))
        painter.end(); self.plate.setPixmap(QPixmap.fromImage(img)); self.entry.clear(); self.entry.setFocus()
    def submit(self):
        try: value=int(self.entry.text())
        except ValueError: return
        self.answer(value)
    def answer(self,i):
        if self.index>=len(self.order):return
        self.answers.append((self.target,i)); self.results.append((self.order[self.index][0], 'Omitida' if i is None else 'Correcta' if i==self.target else 'Incorrecta')); self.index+=1; self.next()
    def show_report(self):
        l=self.report_layout
        while l.count():
            item=l.takeAt(0); w=item.widget()
            if w:w.deleteLater()
        self.elapsed=round(monotonic()-self.started); self.date=datetime.now().strftime('%d/%m/%Y %H:%M'); correct=sum(r=='Correcta' for _,r in self.results); skipped=sum(r=='Omitida' for _,r in self.results); wrong=len(self.order)-correct-skipped
        title=QLabel('INFORME DE PERCEPCIÓN CROMÁTICA'); title.setStyleSheet('font-size:22px;font-weight:600;color:#56E4D4;'); title.setWordWrap(True); l.addWidget(title)
        date=QLabel(self.date+'  |  Evaluación educativa · No clínica'); l.addWidget(date)
        metrics=QFrame(); metrics.setStyleSheet('QFrame{background:#111111;border:1px solid #303030;border-radius:12px;} QLabel{border:0;background:transparent;}'); row=QHBoxLayout(metrics)
        for name,value in [('DESEMPEÑO',f'{correct/len(self.order):.0%}'),('ACIERTOS',str(correct)),('ERRORES',str(wrong)),('OMISIONES',str(skipped))]:
            label=QLabel(f'{value}\n{name}'); label.setAlignment(Qt.AlignmentFlag.AlignCenter); label.setStyleSheet('font-size:19px;padding:12px;'); row.addWidget(label)
        l.addWidget(metrics)
        for group in list(self.GROUPS)+["Discriminación","Igualación"]:
            n=sum(g==group and r=='Correcta' for g,r in self.results); total=sum(g==group for g,_ in self.results); label=QLabel(f'{group}   ·   {n}/{total} aciertos'); l.addWidget(label); bar=QProgressBar(); bar.setRange(0,total); bar.setValue(n); bar.setFormat('%p%'); l.addWidget(bar)
        note=QLabel('Interpretación: el resultado describe únicamente el desempeño en estas muestras. No establece normalidad, tipo ni gravedad del daltonismo. La pantalla, iluminación y agudeza visual pueden afectar los resultados. Si tienes dificultades cotidianas, consulta a un profesional de salud visual.'); note.setWordWrap(True); l.addWidget(note)
        export=QPushButton('Exportar informe PDF'); export.setObjectName('primary'); export.clicked.connect(self.export); l.addWidget(export)
        restart=QPushButton('Realizar nueva evaluación'); restart.clicked.connect(self.restart); l.addWidget(restart); self.pages.setCurrentIndex(2)
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,'Guardar informe','ColorVoz_Informe.pdf','PDF (*.pdf)')
        if not path:return
        if not path.lower().endswith('.pdf'):path+='.pdf'
        correct=sum(r=='Correcta' for _,r in self.results)
        rows=''.join(f'<tr><td>{html.escape(g)}</td><td>{sum(a==g and b=="Correcta" for a,b in self.results)}/4</td></tr>' for g in list(self.GROUPS)+["Discriminación","Igualación"])
        details=''.join(f'<tr><td>{i+1}</td><td>{html.escape(g)}</td><td>{self.answers[i][0]}</td><td>{self.answers[i][1] if self.answers[i][1] is not None else "—"}</td><td>{r}</td></tr>' for i,(g,r) in enumerate(self.results))
        skipped=sum(r=='Omitida' for _,r in self.results); wrong=len(self.order)-correct-skipped
        categories=''.join(f'<tr><td>{html.escape(g)}</td><td>{sum(a==g and b=="Correcta" for a,b in self.results)}</td><td>{sum(a==g and b=="Incorrecta" for a,b in self.results)}</td><td>{sum(a==g and b=="Omitida" for a,b in self.results)}</td></tr>' for g in list(self.GROUPS)+["Discriminación","Igualación"])
        doc=QTextDocument(); doc.setDefaultStyleSheet('body{font-family:Segoe UI;color:#000000;font-size:10pt;} h2{color:#000000;font-size:15pt;} td,th{padding:7px;}')
        doc.setHtml(f"""<body><table width='100%' cellpadding='10'><tr><td><span style='color:#075B65;font-size:24pt;font-weight:bold'>COLORVOZ 360</span><br>VISION LAB / ACCESIBILIDAD</td><td align='right'>Registro de evaluación<br>Uso educativo</td></tr></table><hr><h1 align='center'>INFORME DE PERCEPCIÓN CROMÁTICA</h1><p>Participante: {html.escape(self.person.text() or 'No indicado')}<br>Edad: {html.escape(self.age.text() or 'No indicada')}</p>
        <p>Registro: {self.report_id} &nbsp; | &nbsp; Fecha local: {self.date} &nbsp; | &nbsp; Duración: {self.elapsed} s</p>
        <h2>01 / Resumen de desempeño</h2><table width='100%' bgcolor='#F2F2F2' cellpadding='10'><tr><td><b>{correct/len(self.order):.0%}</b><br>Desempeño</td><td><b>{correct}/{len(self.order)}</b><br>Aciertos</td><td><b>{wrong}</b><br>Errores</td><td><b>{skipped}</b><br>Omisiones</td></tr></table>
        <h2>02 / Metodología</h2><p>Doce láminas de puntos, seis ejercicios de discriminación y seis de igualación. El porcentaje divide aciertos entre 24, incluidas omisiones. No existen baremos clínicos para esta prueba.</p>
        <h2>03 / Resultados por grupo</h2><table width='100%' border='1' cellspacing='0' cellpadding='6'><tr bgcolor='#EEEEEE'><th>Grupo</th><th>Aciertos</th><th>Errores</th><th>Omisiones</th></tr>{categories}</table>
        <h2>Gráfico de aciertos por grupo</h2>{''.join(f'<p>{html.escape(g)}: '+('■'*sum(a==g and b=='Correcta' for a,b in self.results))+('□'*sum(a==g and b!='Correcta' for a,b in self.results))+'</p>' for g in list(self.GROUPS)+['Discriminación','Igualación'])}<h2>04 / Interpretación y recomendaciones</h2><p>El resultado describe el rendimiento en estas muestras únicamente. No permite establecer normalidad, diagnóstico, tipo ni grado de daltonismo. La iluminación, pantalla, filtros y agudeza visual pueden modificar el resultado. Ante dificultades cotidianas, acudir a un profesional de salud visual para pruebas validadas. Utilizar etiquetas, patrones y texto además del color.</p>
        <h2>05 / Registro individual</h2><table width='100%' border='1' cellspacing='0' cellpadding='5'><tr bgcolor='#EEEEEE'><th>Ejercicio</th><th>Grupo</th><th>Esperado</th><th>Indicado</th><th>Resultado</th></tr>{details}</table><p style='color:#000000'>ColorVoz 360 · Proyecto de accesibilidad · Informe generado automáticamente, sin firma clínica.</p></body>""")
        printer=QPrinter(); printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat); printer.setOutputFileName(path); doc.print_(printer)
