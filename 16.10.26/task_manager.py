import sys

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget,#окно
    QVBoxLayout, QHBoxLayout,#вертиклаьный и горизонатльный
    QLabel, QLineEdit, QTextEdit,#подпись и однострочное поле и многострочное поле
    QPushButton, QListWidget, QMessageBox,#кнопка и список и высплывающее окно с сообщением
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Task Manager 2.0")
        self.resize(500, 550)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        #уентральный вертикальный обеькт
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)#отдаем его главному окну

    
        self.label_task = QLabel("Task")
        self.line_edit_task = QLineEdit()#однострочное поле
        self.line_edit_task.setPlaceholderText("Введите название задачи")
        self.line_edit_task.textChanged.connect(self.on_task_text_changed)#при каждом  изменении текста счетчик символов увеливается
        main_layout.addWidget(self.label_task)
        main_layout.addWidget(self.line_edit_task)

        
        self.char_count_label = QLabel("Название: 0 символов")
        main_layout.addWidget(self.char_count_label)


        self.label_description = QLabel("Description")
        self.line_edit_description = QTextEdit()#многострочное поле
        self.line_edit_description.setPlaceholderText("Опишите задачу")
        main_layout.addWidget(self.label_description)
        main_layout.addWidget(self.line_edit_description)



        
        buttons_layout = QHBoxLayout()#горизонтальный лояут для двух кнопок

        self.button_add = QPushButton("Добавить задачу")
        self.button_add.clicked.connect(self.on_add_task)#при клике включается кнопка выше

        self.button_clear = QPushButton("Очистить список")
        self.button_clear.clicked.connect(self.on_clear_list)
        #клдаем кнокпки в гризонатльный лояут
        buttons_layout.addWidget(self.button_add)
        buttons_layout.addWidget(self.button_clear)
        main_layout.addLayout(buttons_layout)#и гор лояут кладем в главный верт

        #Вертикальные список строк
        self.task_list = QListWidget()
        main_layout.addWidget(self.task_list)

        
        self.status_label = QLabel("Задач: 0")#подпись
        main_layout.addWidget(self.status_label)

    
        self.setStyleSheet("""
            QLineEdit, QTextEdit {
                border: 1px solid #FFF8DC;
                border-radius: 4px;
                padding: 6px;
                background-color: #BA55D3;
            }
            QLineEdit:focus, QTextEdit:focus {
                border: 1px solid #F08080;
                background-color: #FFC0CB;
            }
            QPushButton {
                background-color: #FF69B4;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #DDA0DD;
            }
            QPushButton:pressed {
                background-color: #C71585;
            }
            QListWidget {
                border: 1px solid #aaa;
                border-radius: 4px;
                padding: 4px;
                background-color: #FFB6C1;
            }
            QListWidget::item {
                padding: 6px;
            }
            QListWidget::item:selected {
                background-color: #d0e4f7;
                color: black;
            }
        """)



    def on_task_text_changed(self, text):
        count = len(text)
        self.char_count_label.setText(f"Название: {count} символов")

    def on_add_task(self):
        task_name = self.line_edit_task.text().strip()#название без пробелов по краям

        if not task_name:
            QMessageBox.warning(
                self,
                "Ошибка",
                "Название задачи не может быть пустым."
            )
            return

        description = self.line_edit_description.toPlainText().strip()

        line = f"{task_name}"
        if description:
            line += f" — {description}"

        self.task_list.addItem(line)#добалвяем строку в спсисок задач

        self.line_edit_task.clear()#очищаем поде названия
        self.line_edit_description.clear()

        #количество задач в  списке
        self.status_label.setText(f"Задач: {self.task_list.count()}")


    def on_clear_list(self):#очистить список
        if self.task_list.count() == 0:
            QMessageBox.information(
                self,
                "Пусто",
                "Список задач уже пуст."
            )
        else:
            self.task_list.clear()
            self.status_label.setText("Задач: 0")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())