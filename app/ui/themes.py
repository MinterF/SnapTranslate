DARK_THEME = """
QMainWindow, QDialog { background-color: #16171a; color: #e8eaed; }
#MainContainer, #CardPanel {
    background-color: #1e2025;
    border-radius: 10px;
    border: 1px solid #30343c;
}
QMenuBar {
    background-color: #181a1f;
    color: #dfe3e8;
    border-bottom: 1px solid #30343c;
    padding: 4px 6px;
}
QMenuBar::item {
    padding: 5px 10px;
    border-radius: 5px;
    background: transparent;
}
QMenuBar::item:selected { background-color: #0f766e; color: #ffffff; }
QMenu {
    background-color: #1e2025;
    color: #e8eaed;
    border: 1px solid #3a3f49;
    padding: 4px;
}
QMenu::item { padding: 6px 20px; border-radius: 4px; }
QMenu::item:selected { background-color: #0f766e; color: #ffffff; }
QMenu::separator { height: 1px; background: #30343c; margin: 4px 8px; }
QStatusBar {
    background-color: #181a1f;
    color: #9aa1ad;
    border-top: 1px solid #30343c;
}
QMessageBox { background-color: #1e2025; color: #e8eaed; }
QMessageBox QLabel { color: #e8eaed; background-color: transparent; }
QMessageBox QPushButton { min-width: 76px; }
QComboBox, QLineEdit, QKeySequenceEdit, QDoubleSpinBox, QSpinBox, QTextEdit, QPlainTextEdit, QDateEdit {
    background-color: #23262d;
    color: #e8eaed;
    border-radius: 6px;
    padding: 6px 10px;
    border: 1px solid #353942;
}
QComboBox:focus, QLineEdit:focus, QKeySequenceEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus, QDateEdit:focus {
    border: 1px solid #14b8a6;
}
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background-color: #23262d;
    color: #e8eaed;
    selection-background-color: #0f766e;
    selection-color: #ffffff;
    border: 1px solid #3a3f49;
}
QTabWidget::pane {
    border: 1px solid #30343c;
    background-color: #1e2025;
    border-radius: 6px;
    top: -1px;
}
QTabBar::tab {
    background-color: #23262d;
    color: #b8bec8;
    padding: 8px 16px;
    border: 1px solid #30343c;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
}
QTabBar::tab:hover {
    background-color: #2a2e37;
    color: #e8eaed;
}
QTabBar::tab:selected {
    background-color: #0f766e;
    color: #ffffff;
    border-color: #0f766e;
}
QTableWidget, QTableView {
    background-color: #1a1c21;
    alternate-background-color: #21242b;
    color: #e8eaed;
    gridline-color: #2c3038;
    border: 1px solid #30343c;
    border-radius: 6px;
    selection-background-color: #0f766e;
    selection-color: #ffffff;
}
QHeaderView {
    background-color: #23262d;
}
QHeaderView::section {
    background-color: #252830;
    color: #dfe3e8;
    padding: 6px 8px;
    border: 1px solid #30343c;
    font-weight: 600;
}
QHeaderView::section:vertical {
    background-color: #21242b;
    color: #9aa1ad;
    padding: 2px 6px;
    border: 1px solid #30343c;
    font-weight: 400;
}
QTableCornerButton::section {
    background-color: #252830;
    border: 1px solid #30343c;
}
QGroupBox {
    border: 1px solid #30343c;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 10px;
    color: #dfe3e8;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
}
QCheckBox { color: #d5d9e0; spacing: 8px; }
QPushButton {
    background-color: #272b33;
    color: #e8eaed;
    border-radius: 6px;
    padding: 7px 12px;
    font-weight: 500;
    border: 1px solid #383d47;
}
QPushButton:hover { background-color: #323741; border-color: #454b57; }
QPushButton:pressed { background-color: #1f2228; }
QPushButton:disabled { background-color: #1b1d22; color: #767c87; border-color: #2a2e36; }
QPushButton#PrimaryButton {
    background-color: #0f766e;
    border: 1px solid #14b8a6;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover { background-color: #115e59; border-color: #2dd4bf; }
QPushButton#PrimaryButton:pressed { background-color: #134e4a; }
QPushButton#SuccessButton {
    background-color: #166534;
    border: 1px solid #22c55e;
    color: #dcfce7;
    font-weight: 600;
}
QPushButton#SuccessButton:hover { background-color: #14532d; }
QPushButton#DangerButton {
    background-color: #3b1d22;
    border: 1px solid #6b2934;
    color: #fca5a5;
}
QPushButton#DangerButton:hover { background-color: #4e242b; }
QLabel { color: #d0d4dc; }
QLabel#SectionTitle { color: #f3f4f6; font-size: 15px; font-weight: 600; }
QLabel#PageTitle { color: #f3f4f6; font-size: 18px; font-weight: 700; }
QLabel#MutedLabel { color: #9aa1ad; font-size: 11px; }
QLabel#RoleBadge {
    background-color: #163532;
    color: #a7f3d0;
    border: 1px solid #21524c;
    border-radius: 5px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}
QFrame#HistoryCard {
    background-color: #24272e;
    border-radius: 8px;
    border: 1px solid #323640;
}
QLabel#HistoryOrig { color: #a3aab5; font-size: 12px; font-style: italic; }
QLabel#HistoryTrans { color: #f1f3f6; font-size: 13px; font-weight: 600; }
QLabel#HistoryMeta { color: #9399a5; font-size: 10px; }
QTextBrowser {
    background-color: #1e2025;
    color: #e8eaed;
    border: none;
}
QScrollArea { background-color: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: #3b404b; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar:horizontal { background: transparent; height: 8px; }
QScrollBar::handle:horizontal { background: #3b404b; border-radius: 4px; min-width: 24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }
"""

LIGHT_THEME = """
QMainWindow, QDialog { background-color: #f2f3f5; color: #1c2026; }
#MainContainer, #CardPanel {
    background-color: #ffffff;
    border-radius: 10px;
    border: 1px solid #d5d9e0;
}
QMenuBar {
    background-color: #ffffff;
    color: #1c2026;
    border-bottom: 1px solid #d5d9e0;
    padding: 4px 6px;
}
QMenuBar::item { padding: 5px 10px; border-radius: 5px; background: transparent; }
QMenuBar::item:selected { background-color: #0f766e; color: #ffffff; }
QMenu {
    background-color: #ffffff;
    color: #1c2026;
    border: 1px solid #c6ccd6;
    padding: 4px;
}
QMenu::item { padding: 6px 20px; border-radius: 4px; }
QMenu::item:selected { background-color: #0f766e; color: #ffffff; }
QMenu::separator { height: 1px; background: #e1e4ea; margin: 4px 8px; }
QStatusBar {
    background-color: #ffffff;
    color: #525866;
    border-top: 1px solid #d5d9e0;
}
QMessageBox { background-color: #ffffff; color: #1c2026; }
QMessageBox QLabel { color: #1c2026; background-color: transparent; }
QMessageBox QPushButton { min-width: 76px; }
QComboBox, QLineEdit, QKeySequenceEdit, QDoubleSpinBox, QSpinBox, QTextEdit, QPlainTextEdit, QDateEdit {
    background-color: #f7f8fa;
    color: #1c2026;
    border-radius: 6px;
    padding: 6px 10px;
    border: 1px solid #c6ccd6;
}
QComboBox:focus, QLineEdit:focus, QKeySequenceEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus, QDateEdit:focus {
    border: 1px solid #0f766e;
}
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #1c2026;
    selection-background-color: #0f766e;
    selection-color: #ffffff;
    border: 1px solid #c6ccd6;
}
QTabWidget::pane {
    border: 1px solid #d5d9e0;
    background-color: #ffffff;
    border-radius: 6px;
    top: -1px;
}
QTabBar::tab {
    background-color: #e6e9ef;
    color: #2f3540;
    padding: 8px 16px;
    border: 1px solid #d5d9e0;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
}
QTabBar::tab:hover {
    background-color: #dce1ea;
    color: #1c2026;
}
QTabBar::tab:selected {
    background-color: #0f766e;
    color: #ffffff;
    border-color: #0f766e;
}
QTableWidget, QTableView {
    background-color: #ffffff;
    alternate-background-color: #f6f7f9;
    color: #1c2026;
    gridline-color: #e1e4ea;
    border: 1px solid #c6ccd6;
    border-radius: 6px;
    selection-background-color: #0f766e;
    selection-color: #ffffff;
}
QHeaderView {
    background-color: #eef0f4;
}
QHeaderView::section {
    background-color: #eef0f4;
    color: #1c2026;
    padding: 6px 8px;
    border: 1px solid #c6ccd6;
    font-weight: 600;
}
QHeaderView::section:vertical {
    background-color: #eef0f4;
    color: #525866;
    padding: 2px 6px;
    border: 1px solid #c6ccd6;
    font-weight: 400;
}
QTableCornerButton::section {
    background-color: #eef0f4;
    border: 1px solid #c6ccd6;
}
QGroupBox {
    border: 1px solid #c6ccd6;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 10px;
    color: #1c2026;
    font-weight: 600;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; }
QCheckBox { color: #1c2026; spacing: 8px; }
QPushButton {
    background-color: #e6e9ef;
    color: #1c2026;
    border-radius: 6px;
    padding: 7px 12px;
    font-weight: 500;
    border: 1px solid #c6ccd6;
}
QPushButton:hover { background-color: #d8dce4; }
QPushButton:pressed { background-color: #c8cdd8; }
QPushButton:disabled { background-color: #eef0f4; color: #7c8391; border-color: #dde1e8; }
QPushButton#PrimaryButton {
    background-color: #0f766e;
    border: 1px solid #0d9488;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover { background-color: #115e59; }
QPushButton#SuccessButton {
    background-color: #15803d;
    border: 1px solid #166534;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#SuccessButton:hover { background-color: #166534; }
QPushButton#DangerButton {
    background-color: #fee2e2;
    border: 1px solid #fca5a5;
    color: #991b1b;
}
QPushButton#DangerButton:hover { background-color: #fecaca; }
QLabel { color: #2f3540; }
QLabel#SectionTitle { color: #1c2026; font-size: 15px; font-weight: 600; }
QLabel#PageTitle { color: #1c2026; font-size: 18px; font-weight: 700; }
QLabel#MutedLabel { color: #525866; font-size: 11px; }
QLabel#RoleBadge {
    background-color: #ccfbf1;
    color: #115e59;
    border: 1px solid #99f6e4;
    border-radius: 5px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 600;
}
QFrame#HistoryCard {
    background-color: #f6f7f9;
    border-radius: 8px;
    border: 1px solid #dce0e7;
}
QLabel#HistoryOrig { color: #525866; font-size: 12px; font-style: italic; }
QLabel#HistoryTrans { color: #1c2026; font-size: 13px; font-weight: 600; }
QLabel#HistoryMeta { color: #5c6370; font-size: 10px; }
QTextBrowser {
    background-color: #ffffff;
    color: #1c2026;
    border: none;
}
QScrollArea { background-color: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: #c6ccd6; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar:horizontal { background: transparent; height: 8px; }
QScrollBar::handle:horizontal { background: #c6ccd6; border-radius: 4px; min-width: 24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }
"""


def get_theme_stylesheet(theme_name: str) -> str:
    return LIGHT_THEME if theme_name == "light" else DARK_THEME
