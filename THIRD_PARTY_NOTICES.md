# Лицензия и сторонние компоненты

Учебное приложение «Микроклимат» (ЛР №5): GNU General Public License, version 3 (GPL-3.0-only); полный текст в `LICENSE`. Вы можете изучать, изменять и распространять приложение в пределах условий этой лицензии. Условия не распространяются на другие лабораторные работы.

Репозиторий содержит исходный код приложения, редактируемые формы Qt Designer, ресурсы, файл зависимостей и сценарий сборки Windows. В Windows-сборке используются сторонние компоненты со своими лицензиями:

- [PyQt5 5.15.11](https://pypi.org/project/PyQt5/5.15.11/#files), Riverbank Computing Limited, GPLv3. В разделе Files доступен соответствующий архив исходников. [Условия лицензирования PyQt](https://www.riverbankcomputing.com/software/pyqt/intro/).
- Qt 5.15.2, The Qt Company и участники, LGPLv3 для использованных Qt-библиотек. Текст — в `LICENSE-Qt-LGPL-3.txt`, [архив соответствующих исходников Qt](https://download.qt.io/archive/qt/5.15/5.15.2/single/). Перечень сторонних компонентов Qt и их лицензий находится в исходных модулях Qt.
- Python 3.12, Python Software Foundation, [лицензия Python](https://docs.python.org/3.12/license.html).
- PyInstaller 6.12.0, [GPLv2 с исключением для программ, собранных этим инструментом](https://pyinstaller.org/en/v6.12.0/license.html). [Исходники версии](https://github.com/pyinstaller/pyinstaller/tree/v6.12.0).

Установка зависимостей и повторная сборка описаны в `README.md`. Чтобы запустить с другой совместимой версией библиотек Qt, используйте опубликованные исходники и свою среду Python/PyQt5; версия EXE не нужна для такого запуска.
- [PyQt5-sip 12.20.1](https://pypi.org/project/PyQt5-sip/12.20.1/#files), Riverbank Computing Limited, точная версия модуля привязки и исходный архив.
