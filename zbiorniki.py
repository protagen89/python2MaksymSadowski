import sys
import datetime
from PyQt5.QtWidgets import (QApplication, QWidget, QPushButton, QVBoxLayout, 
                             QHBoxLayout, QLabel, QGroupBox, QTextEdit, QSlider)
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QPainter, QColor, QPen, QPainterPath

class Rura:
    def __init__(self, punkty, grubosc=8, kolor=Qt.gray):
        self.punkty = [QPointF(float(p[0]), float(p[1])) for p in punkty]
        self.grubosc = grubosc
        self.kolor_rury = kolor
        self.kolor_cieczy = QColor(0, 180, 255)
        self.czy_plynie = False

    def draw(self, painter):
        if len(self.punkty) < 2: return
        
        path = QPainterPath()
        path.moveTo(self.punkty[0])
        for p in self.punkty[1:]:
            path.lineTo(p)

        pen_rura = QPen(self.kolor_rury, self.grubosc, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen_rura)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        if self.czy_plynie:
            pen_ciecz = QPen(self.kolor_cieczy, self.grubosc - 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen_ciecz)
            painter.drawPath(path)

    def ustaw_przeplyw(self, plynie):
        self.czy_plynie = plynie

class Zbiornik:
    def __init__(self, x, y, width=80, height=100, nazwa=""):
        self.x, self.y = int(x), int(y)
        self.width, self.height = int(width), int(height)
        self.nazwa = nazwa
        self.pojemnosc = 100.0
        self.aktualna_ilosc = 0.0
        self.poziom = 0.0

    def dodaj_ciecz(self, ilosc):
        wolne = self.pojemnosc - self.aktualna_ilosc
        dodano = min(ilosc, wolne)
        self.aktualna_ilosc += dodano
        self.aktualizuj_poziom()
        return dodano

    def usun_ciecz(self, ilosc):
        usunieto = min(ilosc, self.aktualna_ilosc)
        self.aktualna_ilosc -= usunieto
        self.aktualizuj_poziom()
        return usunieto

    def aktualizuj_poziom(self):
        self.poziom = self.aktualna_ilosc / self.pojemnosc

    def ustaw_stan_poczatkowy(self, ilosc):
        self.aktualna_ilosc = min(ilosc, self.pojemnosc)
        self.aktualizuj_poziom()

    def czy_pusty(self): return self.aktualna_ilosc <= 0.1 
    def czy_pelny(self): return self.aktualna_ilosc >= self.pojemnosc - 0.1

    def pt_gora(self): return (self.x + self.width/2, self.y)
    def pt_dol(self): return (self.x + self.width/2, self.y + self.height)
    def pt_lewo(self): return (self.x, self.y + self.height/2)
    def pt_prawo(self): return (self.x + self.width, self.y + self.height/2)

    def draw(self, painter):
        if self.poziom > 0:
            h_cieczy = int(self.height * self.poziom)
            y_start = int(self.y + self.height - h_cieczy)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 120, 255, 200))
            painter.drawRect(self.x + 2, y_start, self.width - 4, h_cieczy - 2)

        pen_kolor = Qt.red if self.poziom >= 1.0 else Qt.white
        pen = QPen(pen_kolor, 3)
        pen.setJoinStyle(Qt.MiterJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(self.x, self.y, self.width, self.height)

        painter.setPen(Qt.white)
        painter.drawText(self.x, self.y - 5, f"{self.nazwa}")
        painter.drawText(self.x + 5, self.y + self.height - 5, f"{int(self.poziom*100)}%")

class Pompa:
    def __init__(self, x, y, nazwa="P1"):
        self.x, self.y = x, y
        self.r = 20
        self.nazwa = nazwa
        self.aktywna = False
        self.kat_obrotu = 0

    def draw(self, painter):
        painter.setPen(QPen(Qt.white, 2))
        painter.setBrush(QColor(60, 60, 60))
        painter.drawEllipse(QPointF(self.x, self.y), self.r, self.r)

        painter.save()
        painter.translate(self.x, self.y)
        if self.aktywna:
            self.kat_obrotu = (self.kat_obrotu + 20) % 360
            color = QColor(0, 255, 0)
        else:
            color = QColor(200, 0, 0)
        
        painter.rotate(self.kat_obrotu)
        painter.setBrush(color)
        path = QPainterPath()
        p1 = QPointF(0, -15); p2 = QPointF(-12, 10); p3 = QPointF(12, 10)
        path.moveTo(p1); path.lineTo(p2); path.lineTo(p3); path.lineTo(p1)
        painter.drawPath(path)
        painter.restore()
        
        painter.setPen(Qt.white)
        painter.drawText(int(self.x - 10), int(self.y + 35), self.nazwa)

class Grzalka:
    def __init__(self, zbiornik):
        self.z = zbiornik
        self.aktywna = False
        self.temp = 20.0

    def draw(self, painter):
        x = self.z.x + 10
        y = self.z.y + self.z.height - 20
        w = self.z.width - 20
        
        kolor = QColor(255, 50, 50) if self.aktywna else QColor(100, 100, 100)
        pen = QPen(kolor, 3)
        painter.setPen(pen)
        
        path = QPainterPath()
        path.moveTo(x, y)
        path.lineTo(x + w/3, y - 10)
        path.lineTo(x + 2*w/3, y + 10)
        path.lineTo(x + w, y)
        painter.drawPath(path)

        painter.setPen(Qt.yellow)
        painter.drawText(self.z.x + self.z.width + 5, self.z.y + self.z.height - 10, f"{self.temp:.1f}°C")

class ScadaWizualizacja(QWidget):
    def __init__(self, logger_callback):
        super().__init__()
        self.setStyleSheet("background-color: #2b2b2b;")
        self.log = logger_callback

        self.z1 = Zbiornik(50, 50, nazwa="Z1 [Sur]")
        self.z2 = Zbiornik(650, 50, nazwa="Z2 [Dod]")
        self.z3 = Zbiornik(350, 200, width=120, height=120, nazwa="Z3 [Mix]")
        self.z4 = Zbiornik(350, 450, width=120, height=80, nazwa="Z4 [Out]")
        self.zbiorniki = [self.z1, self.z2, self.z3, self.z4]

        self.pompa = Pompa(550, 490, nazwa="Pompa P1")
        self.grzalka = Grzalka(self.z3)

        p1_s = self.z1.pt_dol(); p1_k = (self.z3.x + 10, self.z3.y)
        self.rura1 = Rura([p1_s, (p1_s[0], p1_s[1] + 30), (p1_k[0], p1_s[1] + 30), p1_k])

        p2_s = self.z2.pt_dol(); p2_k = (self.z3.x + self.z3.width - 10, self.z3.y)
        self.rura2 = Rura([p2_s, (p2_s[0], p2_s[1] + 30), (p2_k[0], p2_s[1] + 30), p2_k])

        self.rura3 = Rura([self.z3.pt_dol(), self.z4.pt_gora()])

        p4_s = self.z4.pt_prawo(); p_pompa = (self.pompa.x, self.pompa.y); p4_k = self.z1.pt_lewo()
        self.rura4_in = Rura([p4_s, (p_pompa[0], p4_s[1]), p_pompa])
        self.rura4_out = Rura([p_pompa, (p_pompa[0], p_pompa[1] - 400), (self.z1.x - 20, p_pompa[1] - 400), (self.z1.x - 20, self.z1.pt_lewo()[1]), self.z1.pt_lewo()])
        
        self.rura_drain = Rura([self.z4.pt_dol(), (self.z4.pt_dol()[0], self.z4.pt_dol()[1] + 40)])

        self.rury = [self.rura1, self.rura2, self.rura3, self.rura4_in, self.rura4_out, self.rura_drain]
        
        self.fill_z1 = False
        self.fill_z2 = False
        self.drain_z4 = False
        self.pump_active = False
        self.target_temp = 50.0

       
        self.z3_draining = False 

        self.last_heater_state = False
        self.alarm_flags = {z: False for z in self.zbiorniki}

    def logic_step(self):
        
        if self.fill_z1: self.z1.dodaj_ciecz(1.0)
        if self.fill_z2: self.z2.dodaj_ciecz(1.0)
        if self.drain_z4: 
            self.z4.usun_ciecz(2.0)
            self.rura_drain.ustaw_przeplyw(True)
        else:
            self.rura_drain.ustaw_przeplyw(False)

        
        for z in self.zbiorniki:
            if z.czy_pelny() and not self.alarm_flags[z]:
                self.log(f"ALARM: Przepełnienie zbiornika {z.nazwa}!")
                self.alarm_flags[z] = True
            elif not z.czy_pelny():
                self.alarm_flags[z] = False

        
        plynie_1 = False
        if not self.z1.czy_pusty() and not self.z3.czy_pelny():
            ilosc = self.z1.usun_ciecz(0.4)
            self.z3.dodaj_ciecz(ilosc)
            plynie_1 = True
        self.rura1.ustaw_przeplyw(plynie_1)

        plynie_2 = False
        if not self.z2.czy_pusty() and not self.z3.czy_pelny():
            ilosc = self.z2.usun_ciecz(0.4)
            self.z3.dodaj_ciecz(ilosc)
            plynie_2 = True
        self.rura2.ustaw_przeplyw(plynie_2)

       
        if self.z3.poziom > 0.2:
            self.grzalka.aktywna = True
            if not self.last_heater_state:
                self.log(f"ALERT: Grzałka włączona. Cel: {self.target_temp:.1f}°C")
                self.last_heater_state = True
            
            if self.grzalka.temp < self.target_temp: 
                self.grzalka.temp += 0.5
            elif self.grzalka.temp > self.target_temp:
                 self.grzalka.temp -= 0.1
        else:
            self.grzalka.aktywna = False
            self.last_heater_state = False
            if self.grzalka.temp > 20.0: self.grzalka.temp -= 0.2

       
        if (self.grzalka.temp >= self.target_temp) or self.z3.czy_pelny():
            if not self.z3.czy_pusty():
                self.z3_draining = True
        
        
        if self.z3.czy_pusty():
            self.z3_draining = False

        
        plynie_3 = False
        if self.z3_draining and not self.z4.czy_pelny():
            ilosc = self.z3.usun_ciecz(0.5)
            self.z4.dodaj_ciecz(ilosc)
            plynie_3 = True
            
        self.rura3.ustaw_przeplyw(plynie_3)

        
        plynie_pompa = False
        if self.pump_active and not self.z4.czy_pusty():
            self.pompa.aktywna = True
            ilosc = self.z4.usun_ciecz(0.8)
            self.z1.dodaj_ciecz(ilosc)
            plynie_pompa = True
        else:
            self.pompa.aktywna = False

        self.rura4_in.ustaw_przeplyw(plynie_pompa)
        self.rura4_out.ustaw_przeplyw(plynie_pompa)
        
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#2b2b2b"))
        
        for r in self.rury: r.draw(p)
        self.pompa.draw(p)
        for z in self.zbiorniki: z.draw(p)
        self.grzalka.draw(p)

class ControlWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Panel Sterowania (SCADA)")
        self.resize(400, 600)
        
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setStyleSheet("background-color: black; color: #00ff00; font-family: Monospace;")
        self.layout.addWidget(QLabel("Logi systemowe:"))
        self.layout.addWidget(self.log_area)

        self.controls_layout = QVBoxLayout()
        self.layout.addLayout(self.controls_layout)

    def connect_scada(self, scada):
        self.scada = scada
        
        grp_z1 = QGroupBox("Zasilanie Z1")
        lay_z1 = QVBoxLayout()
        self.btn_fill_z1 = QPushButton("Napełniaj Z1")
        self.btn_fill_z1.setCheckable(True)
        self.btn_fill_z1.clicked.connect(lambda: self.toggle_fill('z1', self.btn_fill_z1))
        lay_z1.addWidget(self.btn_fill_z1)
        grp_z1.setLayout(lay_z1)
        self.controls_layout.addWidget(grp_z1)

        grp_z2 = QGroupBox("Zasilanie Z2")
        lay_z2 = QVBoxLayout()
        self.btn_fill_z2 = QPushButton("Napełniaj Z2")
        self.btn_fill_z2.setCheckable(True)
        self.btn_fill_z2.clicked.connect(lambda: self.toggle_fill('z2', self.btn_fill_z2))
        lay_z2.addWidget(self.btn_fill_z2)
        grp_z2.setLayout(lay_z2)
        self.controls_layout.addWidget(grp_z2)

        grp_temp = QGroupBox("Termostat (Z3)")
        lay_temp = QVBoxLayout()
        self.lbl_temp = QLabel("Zadana: 50°C")
        self.lbl_temp.setAlignment(Qt.AlignCenter)
        self.slider_temp = QSlider(Qt.Horizontal)
        self.slider_temp.setRange(20, 90)
        self.slider_temp.setValue(50)
        self.slider_temp.valueChanged.connect(self.update_temp)
        lay_temp.addWidget(self.lbl_temp)
        lay_temp.addWidget(self.slider_temp)
        grp_temp.setLayout(lay_temp)
        self.controls_layout.addWidget(grp_temp)

        grp_z4 = QGroupBox("Odpływ Z4")
        lay_z4 = QVBoxLayout()
        self.btn_drain_z4 = QPushButton("Otwórz Zawór")
        self.btn_drain_z4.setCheckable(True)
        self.btn_drain_z4.clicked.connect(lambda: self.toggle_drain(self.btn_drain_z4))
        lay_z4.addWidget(self.btn_drain_z4)
        grp_z4.setLayout(lay_z4)
        self.controls_layout.addWidget(grp_z4)

        grp_pump = QGroupBox("Recyrkulacja")
        lay_pump = QVBoxLayout()
        self.btn_pump = QPushButton("Pompa Z4->Z1")
        self.btn_pump.setCheckable(True)
        self.btn_pump.clicked.connect(lambda: self.toggle_pump(self.btn_pump))
        lay_pump.addWidget(self.btn_pump)
        grp_pump.setLayout(lay_pump)
        self.controls_layout.addWidget(grp_pump)

    def update_temp(self):
        val = self.slider_temp.value()
        self.scada.target_temp = float(val)
        self.lbl_temp.setText(f"Zadana: {val}°C")

    def toggle_fill(self, tank_id, btn):
        state = btn.isChecked()
        if tank_id == 'z1':
            self.scada.fill_z1 = state
            btn.setText("STOP Z1" if state else "START Z1")
        elif tank_id == 'z2':
            self.scada.fill_z2 = state
            btn.setText("STOP Z2" if state else "START Z2")
        
        action = "Rozpoczęto" if state else "Zatrzymano"
        self.add_log(f"{action} napełnianie {tank_id.upper()}")

    def toggle_drain(self, btn):
        state = btn.isChecked()
        self.scada.drain_z4 = state
        btn.setText("Zamknij Zawór" if state else "Otwórz Zawór")
        action = "Otwarto" if state else "Zamknięto"
        self.add_log(f"{action} zawór odpływowy Z4")

    def toggle_pump(self, btn):
        state = btn.isChecked()
        self.scada.pump_active = state
        btn.setText("STOP Pompa" if state else "START Pompa")
        self.add_log(f"Pompa recyrkulacyjna {'WŁĄCZONA' if state else 'WYŁĄCZONA'}")

    def add_log(self, message):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        entry = f"[{ts}] {message}"
        color = "white"
        if "ALARM" in message: color = "red"
        elif "ALERT" in message: color = "orange"
        
        self.log_area.setTextColor(QColor(color))
        self.log_area.append(entry)

class VisualWindow(QWidget):
    def __init__(self, logger_callback):
        super().__init__()
        self.setWindowTitle("Wizualizacja Procesu")
        self.resize(800, 600)
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)
        
        self.scada = ScadaWizualizacja(logger_callback)
        self.layout.addWidget(self.scada)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.scada.logic_step)
        self.timer.start(50)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    
    control_win = ControlWindow()
    visual_win = VisualWindow(control_win.add_log)
    
    control_win.connect_scada(visual_win.scada)
    
    visual_win.show()
    control_win.show()
    control_win.move(visual_win.x() + visual_win.width() + 10, visual_win.y())
    
    sys.exit(app.exec_())