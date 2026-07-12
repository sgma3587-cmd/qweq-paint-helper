import sys
import os
import random
import urllib.request
from PyQt6.QtCore import Qt, QPoint, QTimer, QByteArray
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QSlider, QFileDialog, QLabel, QCheckBox, QColorDialog, QInputDialog, QMessageBox)
from PyQt6.QtGui import QPainter, QImage, QColor, QBrush

# --- АНИМАЦИЯ ЛЕПЕСТКОВ САКУРЫ ---
class SakuraPetal:
    def __init__(self, width, height):
        self.x = random.randint(0, width)
        self.y = random.randint(-50, 0)
        self.size = random.randint(5, 12)
        self.speed_y = random.uniform(1.0, 2.5)
        self.speed_x = random.uniform(-0.5, 0.5)
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(0.5, 2.0)

    def move(self, width, height):
        self.y += self.speed_y
        self.x += self.speed_x
        self.rotation += self.rot_speed
        if self.y > height or self.x < -20 or self.x > width + 20:
            self.y = random.randint(-50, -10)
            self.x = random.randint(0, width)
# --- ОКНО ОВЕРЛЕЯ ---
class OverlayWindow(QWidget):
    def __init__(self, parent_control):
        super().__init__()
        self.parent_control = parent_control
        self.raw_image = None
        
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setGeometry(300, 300, 400, 400)
        
        self.canvas = QImage(self.size(), QImage.Format.Format_ARGB32)
        self.canvas.fill(QColor(255, 255, 255, 255))

    def set_fixed(self, is_fixed):
        flags = Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint
        if is_fixed:
            flags |= Qt.WindowType.WindowTransparentForInput
        if self.isVisible():
            pos = self.pos()
            size = self.size()
            self.setWindowFlags(flags)
            self.setGeometry(pos.x(), pos.y(), size.width(), size.height())
            self.show()

    def resize_from_center(self, target_w, target_h):
        rect = self.geometry()
        center = rect.center()
        new_x = center.x() - int(target_w / 2)
        new_y = center.y() - int(target_h / 2)
        self.setGeometry(new_x, new_y, target_w, target_h)

    def set_image(self, qimage):
        if qimage and not qimage.isNull():
            self.raw_image = qimage
            self.canvas = self.raw_image.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.update()
    def resizeEvent(self, event):
        if self.raw_image:
            self.canvas = self.raw_image.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        else:
            new_canvas = QImage(self.size(), QImage.Format.Format_ARGB32)
            new_canvas.fill(QColor(255, 255, 255, 255))
            self.canvas = new_canvas
        super().resizeEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            self.update()
        event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawImage(0, 0, self.canvas)

    def closeEvent(self, event):
        self.parent_control.reset_action_button()
        event.accept()
# --- ГЛАВНОЕ МЕНЮ ---
class ControlPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.overlay = None
        self.loaded_qimage = None
        self.advanced_mode = False
        
        self.petals = [SakuraPetal(420, 520) for _ in range(25)]
        
        self.init_ui()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16)

    def init_ui(self):
        self.setWindowTitle("qweq-_-paint helper")
        self.resize(420, 520)
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        
        self.setStyleSheet("""
            QWidget {
                background-color: #0d0d13;
                color: #e2e2e9;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QLabel {
                background: transparent;
                color: #b388ff;
                font-weight: bold;
            }
            QPushButton {
                background-color: #1a1a26;
                border: 2px solid #8a2be2;
                border-radius: 6px;
                color: #ffffff;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2d1b4e;
                border-color: #ba55d3;
            }
            QSlider::groove:horizontal {
                border: 1px solid #332255;
                height: 6px;
                background: #15102a;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #ba55d3;
                border: 1px solid #8a2be2;
                width: 14px;
                margin: -4px 0;
                border-radius: 7px;
            }
            QCheckBox {
                background: transparent;
                color: #e2e2e9;
            }
            QCheckBox::indicator {
                border: 2px solid #8a2be2;
                width: 14px;
                height: 14px;
                background: #0d0d13;
            }
            QCheckBox::indicator:checked {
                background: #ba55d3;
            }
        """)

        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(25, 25, 25, 25)

        self.lbl_title = QLabel("🌸 qweq-_-paint helper")
        self.lbl_title.setStyleSheet("font-size: 16px; color: #ff80ab; font-weight: bold;")
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addWidget(self.lbl_title)

        self.lbl_img = QLabel("Картинка не выбрана")
        self.lbl_img.setStyleSheet("color: #888899;")
        self.lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addWidget(self.lbl_img)

        img_buttons_layout = QHBoxLayout()
        btn_select_file = QPushButton("📁 Из файла")
        btn_select_file.clicked.connect(self.select_image_file)
        img_buttons_layout.addWidget(btn_select_file)
        
        btn_select_url = QPushButton("🌐 По URL ссылке")
        btn_select_url.clicked.connect(self.select_image_url)
        img_buttons_layout.addWidget(btn_select_url)
        self.main_layout.addLayout(img_buttons_layout)

        self.lbl_size_box = QLabel("\nОбщий размер (симметрично от центра):")
        self.main_layout.addWidget(self.lbl_size_box)
        self.slider_size = QSlider(Qt.Orientation.Horizontal)
        self.slider_size.setRange(100, 1200)
        self.slider_size.setValue(400)
        self.slider_size.valueChanged.connect(self.update_overlay_size)
        self.main_layout.addWidget(self.slider_size)

        self.adv_widget = QWidget()
        self.adv_widget.setStyleSheet("background: transparent;")
        adv_layout = QVBoxLayout(self.adv_widget)
        adv_layout.setContentsMargins(0, 0, 0, 0)
        
        adv_layout.addWidget(QLabel("Точная Ширина:"))
        self.slider_w = QSlider(Qt.Orientation.Horizontal)
        self.slider_w.setRange(100, 1920)
        self.slider_w.setValue(400)
        self.slider_w.valueChanged.connect(self.update_overlay_advanced)
        adv_layout.addWidget(self.slider_w)

        adv_layout.addWidget(QLabel("Точная Высота:"))
        self.slider_h = QSlider(Qt.Orientation.Horizontal)
        self.slider_h.setRange(100, 1080)
        self.slider_h.setValue(400)
        self.slider_h.valueChanged.connect(self.update_overlay_advanced)
        adv_layout.addWidget(self.slider_h)
        
        self.adv_widget.setVisible(False)
        self.main_layout.addWidget(self.adv_widget)

        self.btn_adv = QPushButton("⚙️ Расширенные настройки")
        self.btn_adv.setStyleSheet("border-color: #3f51b5; color: #9fa8da;")
        self.btn_adv.clicked.connect(self.toggle_advanced)
        self.main_layout.addWidget(self.btn_adv)

        self.main_layout.addWidget(QLabel("\nПрозрачность:"))
        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(10, 100)
        self.slider_opacity.setValue(100)
        self.slider_opacity.valueChanged.connect(self.update_opacity)
        self.main_layout.addWidget(self.slider_opacity)

        self.check_fix = QCheckBox("📌 Зафиксировать окно (клик сквозь)")
        self.check_fix.stateChanged.connect(self.toggle_fix)
        self.main_layout.addWidget(self.check_fix)

        self.btn_action = QPushButton("🚀 ВЫВЕСТИ ФОТО")
        self.set_action_style_open()
        self.btn_action.clicked.connect(self.handle_action_button)
        self.main_layout.addWidget(self.btn_action)

        self.setLayout(self.main_layout)
    def update_animation(self):
        for petal in self.petals:
            petal.move(self.width(), self.height())
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        petal_color = QColor(255, 182, 193, 180)
        painter.setBrush(QBrush(petal_color))
        painter.setPen(Qt.PenStyle.NoPen)
        for petal in self.petals:
            painter.save()
            painter.translate(petal.x, petal.y)
            painter.rotate(petal.rotation)
            painter.drawEllipse(int(-petal.size/2), int(-petal.size/2), petal.size, int(petal.size * 1.5))
            painter.restore()

    def set_action_style_open(self):
        self.btn_action.setStyleSheet("""
            QPushButton {
                background-color: #8a2be2; 
                border: 2px solid #ba55d3;
                color: #ffffff; 
                font-weight: bold; 
                font-size: 14px; 
                height: 40px;
            }
            QPushButton:hover {
                background-color: #ba55d3;
                border-color: #ff80ab;
            }
        """)

    def set_action_style_close(self):
        self.btn_action.setStyleSheet("""
            QPushButton {
                background-color: #c62828; 
                border: 2px solid #ff5252;
                color: #ffffff; 
                font-weight: bold; 
                font-size: 14px; 
                height: 40px;
            }
            QPushButton:hover {
                background-color: #e53935;
                border-color: #ff8a80;
            }
        """)

    def select_image_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            img = QImage(file_path)
            if not img.isNull():
                self.loaded_qimage = img
                self.lbl_img.setText(f"Выбрано: {os.path.basename(file_path)}")
                if self.overlay and self.overlay.isVisible():
                    self.overlay.set_image(self.loaded_qimage)

    def select_image_url(self):
        url, ok = QInputDialog.getText(self, "Ввод URL", "Вставьте прямую ссылку на картинку:")
        if ok and url.strip():
            try:
                headers = {'User-Agent': 'Mozilla/5.0'}
                req = urllib.request.Request(url.strip(), headers=headers)
                with urllib.request.urlopen(req, timeout=10) as response:
                    img_data = response.read()
                
                qbyte_array = QByteArray(img_data)
                img = QImage.fromData(qbyte_array)
                
                if img and not img.isNull():
                    self.loaded_qimage = img
                    self.lbl_img.setText("Выбрано изображение по URL")
                    if self.overlay and self.overlay.isVisible():
                        self.overlay.set_image(self.loaded_qimage)
                else:
                    QMessageBox.warning(self, "Ошибка", "Формат картинки не поддерживается.")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось скачать: {str(e)}")

    def handle_action_button(self):
        if self.overlay and self.overlay.isVisible():
            self.overlay.close()
            self.reset_action_button()
        else:
            if not self.overlay:
                self.overlay = OverlayWindow(self)
            
            if self.advanced_mode:
                self.overlay.resize_from_center(self.slider_w.value(), self.slider_h.value())
            else:
                val = self.slider_size.value()
                self.overlay.resize_from_center(val, val)
                
            self.update_opacity(self.slider_opacity.value())
            self.overlay.show()
            
            if self.loaded_qimage:
                self.overlay.set_image(self.loaded_qimage)
                
            self.btn_action.setText("❌ УБРАТЬ ФОТО")
            self.set_action_style_close()

    def reset_action_button(self):
        self.btn_action.setText("🚀 ВЫВЕСТИ ФОТО")
        self.set_action_style_open()

    def toggle_advanced(self):
        self.advanced_mode = not self.advanced_mode
        self.adv_widget.setVisible(self.advanced_mode)
        self.slider_size.setVisible(not self.advanced_mode)
        self.lbl_size_box.setVisible(not self.advanced_mode)
        self.btn_adv.setText("🔼 Скрыть точные размеры" if self.advanced_mode else "⚙️ Расширенные настройки")

    def update_overlay_size(self):
        if self.overlay and not self.advanced_mode:
            val = self.slider_size.value()
            self.overlay.resize_from_center(val, val)

    def update_overlay_advanced(self):
        if self.overlay and self.advanced_mode:
            self.overlay.resize_from_center(self.slider_w.value(), self.slider_h.value())

    def update_opacity(self, value):
        if self.overlay:
            self.overlay.setWindowOpacity(value / 100.0)

    def toggle_fix(self, state):
        if self.overlay:
            self.overlay.set_fixed(state == 2)

    def closeEvent(self, event):
        if self.overlay:
            self.overlay.close()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    panel = ControlPanel()
    panel.show()
    sys.exit(app.exec())
