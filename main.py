#!/usr/bin/env python3
"""ELSFP UART bench console. Never sends settings automatically."""
import sys
import time
import re
from datetime import datetime
from pathlib import Path
import serial
from serial.tools import list_ports
from PyQt5 import QtCore, QtWidgets
from protocol import ConsoleState, Pending
from laser_page import LaserPage
from msm_page import MsmPage
from system_page import SystemPage
from thermal_page import ThermalPage


APP_STYLE = '''
QMainWindow, QWidget {
    background: #0d100c;
    color: #e5e2d4;
    font-family: "Bahnschrift", "Segoe UI", "Noto Sans", sans-serif;
    font-size: 16px;
}
QMainWindow#mainWindow {
    background: #080a07;
}
QFrame#titleBar {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 #171b12, stop:0.58 #2a3020, stop:1 #11150e);
    border: 1px solid #6f803d;
    border-radius: 9px;
    background-image: url(TACTICAL_CAMO);
    background-repeat: repeat;
    background-position: center;
}
QLabel#appTitle {
    color: #f0ecd7;
    font-size: 29px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#appSubtitle {
    color: #a3b872;
    font-size: 14px;
    font-weight: 600;
    letter-spacing: 1px;
}
QLabel#headerBadge {
    background: #1e2114;
    border: 1px solid #b78b3b;
    border-radius: 11px;
    color: #e8ce8a;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
    padding: 5px 10px;
}
QLabel#connectionStatus {
    background: #171c11;
    border: 1px solid #708643;
    border-radius: 6px;
    color: #c4e384;
    font-weight: 600;
    padding: 7px 10px;
}
QFrame#systemSummary {
    background: #151a10;
    border: 1px solid #60763a;
    border-radius: 6px;
}
QLabel#summaryTitle {
    color: #c4d96f;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#summaryValue {
    background: #0b0e0a;
    border: 1px solid #3f4b2a;
    border-radius: 4px;
    color: #f0ecd7;
    font-family: "JetBrains Mono", "Cascadia Mono", "Consolas", monospace;
    padding: 5px 8px;
}
QFrame#thermalCard {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #202819, stop:1 #10150d);
    border: 1px solid #4f6334;
    border-radius: 4px;
}
QLabel#thermalName {
    color: #b7cc7c;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#thermalValue {
    color: #f4edcf;
    font-family: "JetBrains Mono", "Cascadia Mono", "Consolas", monospace;
    font-weight: 700;
}
QLabel#thresholdHint {
    color: #d8b85c;
    font-size: 12px;
    font-weight: 600;
}
QGroupBox {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #1a1e15, stop:1 #10130d);
    border: 1px solid #4e5d30;
    border-radius: 8px;
    color: #c2d989;
    font-weight: 700;
    margin-top: 14px;
    padding: 13px 10px 10px 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 11px;
    padding: 0 6px;
}
QPushButton {
    background: #24291a;
    border: 1px solid #63733c;
    border-radius: 5px;
    color: #fff9e6;
    font-family: "Segoe UI", "Noto Sans", sans-serif;
    font-size: 16px;
    font-weight: 700;
    min-height: 18px;
    padding: 6px 13px;
}
QPushButton:hover { background: #353d22; border-color: #bbc86d; }
QPushButton:pressed { background: #151a0e; }
QPushButton:disabled { background: #171914; border-color: #32382a; color: #696c5e; }
QPushButton#connectButton {
    background: #537a22;
    border-color: #b6df64;
    color: #ffffff;
    min-width: 94px;
}
QPushButton#connectButton:hover { background: #6b9630; }
QPushButton#actionButton {
    background: #526f27;
    border-color: #d5dc8c;
    color: #fffceb;
}
QPushButton#actionButton:hover {
    background: #668b32;
    border-color: #fff0ad;
}
QComboBox, QSpinBox, QLineEdit {
    background: #0b0e0a;
    border: 1px solid #596a38;
    border-radius: 4px;
    color: #e6e4d7;
    min-height: 20px;
    padding: 3px 7px;
}
QComboBox:hover, QSpinBox:hover { border-color: #c2d471; }
QComboBox QAbstractItemView {
    background: #151911;
    border: 1px solid #708643;
    color: #e6e4d7;
    selection-background-color: #4b6128;
}
QTabWidget::pane {
    border: 1px solid #4f5d31;
    background: #10130d;
    top: -1px;
}
QTabBar::tab {
    background: #1a1e15;
    border: 1px solid #46542c;
    border-bottom: 0;
    color: #aeb791;
    min-width: 95px;
    padding: 8px 16px;
}
QTabBar::tab:selected {
    background: #37401f;
    border-color: #c59a49;
    color: #fff4cb;
    font-weight: 700;
}
QTabBar::tab:hover:!selected { background: #2b321c; color: #e7e5d4; }
QTableWidget {
    background: #0d100c;
    alternate-background-color: #151911;
    border: 1px solid #4c5930;
    gridline-color: #3d472a;
    color: #ebe7d8;
    selection-background-color: #52692d;
    selection-color: #ffffff;
}
QHeaderView::section {
    background: #394421;
    border: 0;
    border-right: 1px solid #6b7a43;
    border-bottom: 1px solid #8b7335;
    color: #f0eccf;
    font-weight: 700;
    padding: 6px;
}
QPlainTextEdit#consoleLog {
    background: #080a07;
    border: 1px solid #596a38;
    color: #bedb80;
    font-family: "JetBrains Mono", "Cascadia Mono", "Consolas", monospace;
    font-size: 15px;
    selection-background-color: #4d632c;
}
QSplitter::handle { background: #4b5831; height: 4px; }
QScrollBar:vertical { background: #0c0f0a; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #66783d; min-height: 24px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
'''


class LogWindow(QtWidgets.QDialog):
    cleared = QtCore.pyqtSignal()
    command_submitted = QtCore.pyqtSignal(str)

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle('ELSFP UART Log')
        self.resize(760, 520)

        layout = QtWidgets.QVBoxLayout(self)
        self.log = QtWidgets.QPlainTextEdit()
        self.log.setObjectName('consoleLog')
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)
        layout.addWidget(self.log)

        command_row = QtWidgets.QHBoxLayout()
        self.command_input = QtWidgets.QLineEdit()
        self.command_input.setMaxLength(64)
        self.command_input.setPlaceholderText('Type a UART command, then press Enter')
        self.command_input.returnPressed.connect(self.submit_command)
        send = QtWidgets.QPushButton('Send command')
        send.setObjectName('actionButton')
        send.clicked.connect(self.submit_command)
        command_row.addWidget(QtWidgets.QLabel('Command'))
        command_row.addWidget(self.command_input, 1)
        command_row.addWidget(send)
        layout.addLayout(command_row)

        actions = QtWidgets.QHBoxLayout()
        self.always_on_top = QtWidgets.QCheckBox('Always on top')
        self.always_on_top.toggled.connect(self.set_always_on_top)
        clear = QtWidgets.QPushButton('Clear log')
        clear.clicked.connect(self.cleared.emit)
        close = QtWidgets.QPushButton('Close')
        close.clicked.connect(self.close)
        actions.addWidget(self.always_on_top)
        actions.addStretch()
        actions.addWidget(clear)
        actions.addWidget(close)
        layout.addLayout(actions)

    def set_always_on_top(self, enabled):
        self.setWindowFlag(QtCore.Qt.WindowStaysOnTopHint, enabled)
        self.show()

    def submit_command(self):
        command = self.command_input.text().strip()
        if command:
            self.command_submitted.emit(command)
            self.command_input.clear()


class Window(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setObjectName('mainWindow')
        self.setWindowTitle('ELSFP UART Tool — 8 Lane')
        self.resize(1120, 780)
        self.port = None
        self.pending = None
        self.buffer = bytearray()
        self.state = ConsoleState()
        self.deadline = 0
        self.tx_buttons = []
        self.setting_buttons = []
        self.query_until = 0
        self.summary_refresh_queue = []
        self.log_window = None
        root = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(root)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        self.setCentralWidget(root)

        title_bar = QtWidgets.QFrame()
        title_bar.setObjectName('titleBar')
        header = QtWidgets.QHBoxLayout(title_bar)
        header.setContentsMargins(16, 10, 16, 10)
        header_text = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel('ELSFP // TACTICAL CONSOLE')
        title.setObjectName('appTitle')
        subtitle = QtWidgets.QLabel('8-LANE MODULE CONTROL // UART DIAGNOSTICS')
        subtitle.setObjectName('appSubtitle')
        header_text.addWidget(title)
        header_text.addWidget(subtitle)
        header.addLayout(header_text)
        header.addStretch()
        badge = QtWidgets.QLabel('UART // CMIS // 08')
        badge.setObjectName('headerBadge')
        header.addWidget(badge)
        layout.addWidget(title_bar)

        link = QtWidgets.QHBoxLayout()
        self.ports = QtWidgets.QComboBox(); self.ports.setEditable(True)
        refresh = QtWidgets.QPushButton('Refresh ports'); refresh.clicked.connect(self.refresh_ports)
        self.baud = QtWidgets.QComboBox(); self.baud.addItems(['115200', '9600', '57600', '230400'])
        self.connect_button = QtWidgets.QPushButton('Connect'); self.connect_button.setObjectName('connectButton'); self.connect_button.clicked.connect(self.toggle)
        self.status = QtWidgets.QLabel('Disconnected'); self.status.setObjectName('connectionStatus')
        for widget in (QtWidgets.QLabel('Port'), self.ports, refresh, QtWidgets.QLabel('Baud'), self.baud, self.connect_button, self.status): link.addWidget(widget)
        layout.addLayout(link)

        summary = QtWidgets.QFrame()
        summary.setObjectName('systemSummary')
        summary_layout = QtWidgets.QHBoxLayout(summary)
        summary_layout.setContentsMargins(8, 4, 8, 4)
        summary_layout.setSpacing(5)
        thermal_title = QtWidgets.QLabel('THERMAL')
        thermal_title.setObjectName('summaryTitle')
        summary_layout.addWidget(thermal_title)
        self.thermal_cards = [self._thermal_card(summary_layout, name)
                              for name in ('TEC1', 'TEC2', 'MOD')]
        self.summary_msm = self._summary_field(summary_layout, 'MSM', '—')
        self.summary_ddm = self._summary_field(summary_layout, 'DDM', 'Alarm: —  Warning: —')
        refresh_summary = QtWidgets.QPushButton('Refresh')
        refresh_summary.setObjectName('actionButton')
        refresh_summary.clicked.connect(self.refresh_summary)
        summary_layout.addWidget(refresh_summary)
        layout.addWidget(summary)

        self.tabs = QtWidgets.QTabWidget()
        self.laser_page = LaserPage()
        self.msm_page = MsmPage()
        self.system_page = SystemPage()
        self.thermal_page = ThermalPage()
        self.thermal_page.refresh_requested.connect(self.refresh_thermal_page)
        for title, page in [('Laser', self.laser_page), ('Thermal', self.thermal_page), ('MSM', self.msm_page), ('System', self.system_page)]:
            self.tabs.addTab(page, title)
            page.command.connect(self.send)
            self.tx_buttons.extend(page.tx_buttons)
            self.setting_buttons.extend(page.setting_buttons)
        self.table = self.laser_page.table
        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self.splitter.addWidget(self.tabs)
        layout.addWidget(self.splitter, 1)
        self.log = QtWidgets.QPlainTextEdit(); self.log.setObjectName('consoleLog'); self.log.setReadOnly(True); self.log.setMaximumBlockCount(5000)
        self.splitter.addWidget(self.log)
        self.splitter.setSizes([540, 180])
        actions = QtWidgets.QHBoxLayout()
        open_log = QtWidgets.QPushButton('Open log window'); open_log.clicked.connect(self.open_log_window)
        clear = QtWidgets.QPushButton('Clear log'); clear.clicked.connect(self.clear_log)
        save = QtWidgets.QPushButton('Save log'); save.clicked.connect(self.save_log)
        actions.addWidget(open_log); actions.addWidget(clear); actions.addWidget(save); layout.addLayout(actions)
        self.timer = QtCore.QTimer(self); self.timer.timeout.connect(self.poll); self.timer.start(20)
        self.refresh_ports(); self.reset_table(); self.reset_summary(); self.update_buttons()

    def refresh_ports(self):
        current = self.ports.currentText(); self.ports.clear()
        self.ports.addItems([p.device for p in list_ports.comports()])
        if current: self.ports.setCurrentText(current)

    def reset_table(self):
        for row in range(8):
            for col in range(8): self.table.setItem(row, col, QtWidgets.QTableWidgetItem(str(row + 1) if col == 0 else '—'))

    @staticmethod
    def _summary_field(layout, title, initial):
        section = QtWidgets.QVBoxLayout()
        label = QtWidgets.QLabel(title)
        label.setObjectName('summaryTitle')
        value = QtWidgets.QLabel(initial)
        value.setObjectName('summaryValue')
        section.addWidget(label)
        section.addWidget(value)
        layout.addLayout(section, 1)
        return value

    @staticmethod
    def _thermal_card(layout, name):
        card = QtWidgets.QFrame()
        card.setObjectName('thermalCard')
        card_layout = QtWidgets.QHBoxLayout(card)
        card_layout.setContentsMargins(6, 2, 6, 2)
        label = QtWidgets.QLabel(name)
        label.setObjectName('thermalName')
        value = QtWidgets.QLabel('—')
        value.setObjectName('thermalValue')
        led = QtWidgets.QLabel()
        led.setFixedSize(12, 12)
        led.setToolTip('No telemetry received')
        card_layout.addWidget(label)
        card_layout.addWidget(value)
        card_layout.addWidget(led)
        layout.addWidget(card, 1)
        return {'frame': card, 'value': value, 'led': led,
                'known': False, 'temp': '--', 'current': '--'}

    @staticmethod
    def _format_temperature(text):
        if text == '--':
            return '—'
        return f'{int(text.split()[0]) / 1000.0:.1f}°C'

    @staticmethod
    def _set_thermal_led(card, state):
        palette = {
            'unknown': ('#353b31', '#69705d', '#151912', '#d6d3c5', 'No telemetry received'),
            'normal': ('#4fae5d', '#b2ef9a', '#15251a', '#c5f0b5', 'Normal'),
            'warning': ('#d7a72f', '#ffe17a', '#2a2412', '#ffdf81', 'DDM warning'),
            'alarm': ('#d55353', '#ffabab', '#2b1515', '#ffb2b2', 'DDM alarm'),
        }
        color, border, background, text, tip = palette[state]
        card['frame'].setStyleSheet(
            f'background: {background}; border: 1px solid {border}; border-radius: 4px;')
        card['value'].setStyleSheet(f'color: {text};')
        card['led'].setStyleSheet(
            f'background: {color}; border: 1px solid {border}; border-radius: 6px;')
        card['led'].setToolTip(tip)

    def _update_thermal_leds(self):
        masks = (0x00000005, 0x0000000A, 0x00000010)
        for card, mask in zip(self.thermal_cards, masks):
            if self.summary_alarm_bits & mask:
                state = 'alarm'
            elif self.summary_warning_bits & mask:
                state = 'warning'
            elif card['known']:
                state = 'normal'
            else:
                state = 'unknown'
            self._set_thermal_led(card, state)

    def reset_summary(self):
        self.summary_alarm_bits = 0
        self.summary_warning_bits = 0
        for card in self.thermal_cards:
            card['value'].setText('—')
            card['known'] = False
            card['temp'] = '--'
            card['current'] = '--'
        self._update_thermal_leds()
        self.summary_msm.setText('—')
        self.summary_msm.setStyleSheet('')
        self.summary_ddm.setText('Alarm: —  Warning: —')
        self.summary_ddm.setStyleSheet('')

    def refresh_summary(self):
        self._start_read_sequence([
            'get tec temperature 1',
            'get tec current 1',
            'get tec temperature 2',
            'get tec current 2',
            'get module temperature',
            'get msm status',
            'get ddm status',
        ], 'Refreshing monitor')

    def refresh_thermal_page(self):
        self._start_read_sequence([
            'get tec temperature 1',
            'get tec current 1',
            'get tec temperature 2',
            'get tec current 2',
            'get module temperature',
            'get ddm status',
        ], 'Refreshing thermal')

    def _start_read_sequence(self, commands, status):
        if (self.port is None or self.pending is not None or self.summary_refresh_queue or
                time.monotonic() < self.query_until):
            return
        self.summary_refresh_queue = list(commands)
        self.query_until = time.monotonic() + len(commands) * 0.2 + 0.3
        self.status.setText(status)
        self._send_next_summary_query()
        self.update_buttons()

    def _send_next_summary_query(self):
        if not self.summary_refresh_queue or self.port is None:
            self.summary_refresh_queue.clear()
            return
        command = self.summary_refresh_queue.pop(0)
        try:
            payload = command.encode('ascii') + b'\r\n'
            if self.port.write(payload) != len(payload):
                raise OSError('Partial write; command state unknown')
            self.append('TX', command)
        except (serial.SerialException, OSError) as exc:
            self.summary_refresh_queue.clear()
            self.disconnect('TX error: ' + str(exc))
            return
        # Every summary query has a short fixed response. Sending sequentially
        # keeps the firmware's 64-byte command path and existing tabs untouched.
        QtCore.QTimer.singleShot(180, self._send_next_summary_query)

    def update_summary(self, line):
        msm = re.search(r'\[CMD\] MSM=(\w+) seq=(\d+) power=(\d+)', line)
        if msm:
            power = {0: 'Unknown', 1: 'Low', 2: 'High'}.get(int(msm[3]), msm[3])
            self.summary_msm.setText(f'{msm[1]} / {power}')
            colors = {
                'ModuleReady': '#aeea95',
                'ModuleFault': '#ff9a9a',
                'ModuleLowPwr': '#f0d06d',
                'ModulePwrUp': '#f0d06d',
                'ModulePwrDn': '#f0d06d',
                'Resetting': '#93cbed',
                'Reset': '#93cbed',
                'MgmtInit': '#93cbed',
            }
            color = colors.get(msm[1], '#c7c7bd')
            self.summary_msm.setStyleSheet(
                f'border-color: {color}; color: {color}; font-weight: 700;')
            return
        tec = re.search(r'\[CMD\] TEC([12]): temp=(--|-?\d+ mdegC) current=(--|-?\d+ mA)', line)
        if tec:
            index = int(tec[1]) - 1
            card = self.thermal_cards[index]
            card['temp'] = tec[2]
            card['current'] = tec[3]
            card['value'].setText(self._format_temperature(tec[2]))
            card['value'].setToolTip(
                f'Temperature: {tec[2]}\nTEC current: {tec[3]}')
            card['known'] = tec[2] != '--' or tec[3] != '--'
            self._update_thermal_leds()
            return
        tec_temp = re.search(r'\[CMD\] TEC([12]) temperature=(--|-?\d+ mdegC)', line)
        if tec_temp:
            card = self.thermal_cards[int(tec_temp[1]) - 1]
            card['temp'] = tec_temp[2]
            card['value'].setText(self._format_temperature(card['temp']))
            card['value'].setToolTip(f'Temperature: {card["temp"]}\nTEC current: {card["current"]}')
            card['known'] = card['temp'] != '--' or card['current'] != '--'
            self._update_thermal_leds()
            return
        tec_current = re.search(r'\[CMD\] TEC([12]) current=(--|-?\d+ mA)', line)
        if tec_current:
            card = self.thermal_cards[int(tec_current[1]) - 1]
            card['current'] = tec_current[2]
            card['value'].setToolTip(f'Temperature: {card["temp"]}\nTEC current: {card["current"]}')
            card['known'] = card['temp'] != '--' or card['current'] != '--'
            self._update_thermal_leds()
            return
        module = re.search(r'\[CMD\] Module temperature=(--|-?\d+ mdegC)', line)
        if module:
            card = self.thermal_cards[2]
            card['value'].setText(self._format_temperature(module[1]))
            card['value'].setToolTip('Module temperature')
            card['known'] = module[1] != '--'
            self._update_thermal_leds()
            return
        ddm = re.search(r'\[CMD\] DDM: alarm=(0x[\dA-Fa-f]+) warning=(0x[\dA-Fa-f]+)', line)
        if ddm:
            self.summary_alarm_bits = int(ddm[1], 16)
            self.summary_warning_bits = int(ddm[2], 16)
            self.summary_ddm.setText(f'Alarm: {ddm[1]}  Warning: {ddm[2]}')
            self.summary_ddm.setToolTip(
                f'DDM Alarm: {ddm[1]}\nDDM Warning: {ddm[2]}')
            if int(ddm[1], 16):
                self.summary_ddm.setStyleSheet('border-color: #d96a6a; color: #ffabab;')
            elif int(ddm[2], 16):
                self.summary_ddm.setStyleSheet('border-color: #d6b24c; color: #f4d774;')
            else:
                self.summary_ddm.setStyleSheet('border-color: #4e7542; color: #bfe29e;')
            self._update_thermal_leds()

    def append(self, direction, text):
        line = f'{datetime.now():%H:%M:%S.%f}'[:-3] + f' {direction} {text}'
        self.log.appendPlainText(line)
        if self.log_window is not None and self.log_window.isVisible():
            self.log_window.log.appendPlainText(line)

    def open_log_window(self):
        if self.log_window is None:
            self.log_window = LogWindow(self)
            self.log_window.cleared.connect(self.clear_log)
            self.log_window.command_submitted.connect(self.send_manual_command)
        self.log_window.log.setPlainText(self.log.toPlainText())
        self.log_window.show()
        self.log_window.raise_()
        self.log_window.activateWindow()

    def clear_log(self):
        self.log.clear()
        if self.log_window is not None:
            self.log_window.log.clear()
        self.msm_page.clear_path()

    def send_manual_command(self, command):
        if self.port is None:
            self.status.setText('Connect before sending a command')
            return
        self.send(command)

    def update_buttons(self):
        ready = self.port is not None and time.monotonic() >= self.query_until
        for button in self.tx_buttons:
            button.setEnabled(ready and (self.pending is None or button not in self.setting_buttons))
        self.ports.setEnabled(self.port is None); self.baud.setEnabled(self.port is None)

    def toggle(self):
        if self.port:
            self.disconnect('Disconnected')
            return
        try:
            self.port = serial.Serial(self.ports.currentText().strip(), int(self.baud.currentText()), timeout=0, write_timeout=0.2, rtscts=False, dsrdtr=False, xonxoff=False)
            self.buffer.clear(); self.pending = None; self.state = ConsoleState(); self.reset_table()
            self.msm_page.reset(); self.thermal_page.reset(); self.system_page.reset(); self.reset_summary(); self.query_until = 0
            self.connect_button.setText('Disconnect'); self.status.setText('Connected')
            self.append('INFO', 'Connected')
        except (serial.SerialException, ValueError, OSError) as exc:
            self.port = None; self.status.setText(str(exc))
        self.update_buttons()

    def disconnect(self, reason):
        if self.port:
            try: self.port.close()
            except (serial.SerialException, OSError): pass
        self.port = None; self.pending = None; self.buffer.clear()
        self.state.lane = None
        self.reset_table(); self.msm_page.reset(); self.thermal_page.reset(); self.system_page.reset(); self.reset_summary()
        self.connect_button.setText('Connect'); self.status.setText(reason); self.append('INFO', reason); self.update_buttons()

    def send(self, command, opcode=None):
        if not self.port or (opcode is not None and self.pending) or time.monotonic() < self.query_until: return
        try:
            # Enforce the firmware's 64-byte line limit for every UART command.
            data = command.encode('ascii')
            if len(data) > 64: raise ValueError('Command exceeds 64 bytes')
            if opcode is not None:
                self.pending = Pending(opcode); self.deadline = time.monotonic() + 6
                self.status.setText('Waiting: ' + command)
            else:
                self.query_until = time.monotonic() + 1.5
                self.status.setText('Sent: ' + command)
            self.state.lane = None
            payload = data + b'\r\n'
            if self.port.write(payload) != len(payload): raise OSError('Partial write; command state unknown')
            self.append('TX', command)
        except (serial.SerialException, OSError, ValueError) as exc:
            self.disconnect('TX error: ' + str(exc))
        self.update_buttons()

    def poll(self):
        if not self.port: return
        try:
            data = self.port.read(min(self.port.in_waiting, 4096))
            if data:
                self.buffer.extend(data)
                while b'\n' in self.buffer:
                    raw, _, rest = self.buffer.partition(b'\n'); self.buffer = bytearray(rest)
                    self.on_line(raw.rstrip(b'\r').decode('ascii', errors='replace'))
                if len(self.buffer) > 8192:
                    self.append('RX', '[overlong/incomplete line discarded]'); self.buffer.clear(); self.state.lane = None
            if self.pending and time.monotonic() >= self.deadline:
                # Release the UI only; the firmware request may still execute.
                self.pending = None
                message = 'Timeout (6 s): result unknown'
                self.status.setText(message)
                self.append('INFO', message)
            self.update_buttons()
        except (serial.SerialException, OSError) as exc:
            self.disconnect('RX error: ' + str(exc))

    def on_line(self, line):
        self.append('RX', line)
        # Text queries have no request ID. A Cmd response releases the next
        # queued UI query, while setting commands remain governed by pending.
        if self.pending is None and line.startswith('[CMD]'):
            self.query_until = 0
        self.msm_page.receive(line)
        self.thermal_page.receive(line)
        self.system_page.receive(line)
        self.update_summary(line)
        row = self.state.parse(line)
        if row is not None:
            values = self.state.rows[row]
            for col, key in enumerate(['enable', 'bias', 'power', 'apc', 'actual', 'measured'], 1):
                self.table.item(row, col).setText(values.get(key, '—'))
            self.table.item(row, 7).setText(datetime.now().strftime('%H:%M:%S'))
        if self.pending:
            outcome = self.pending.consume(line)
            if outcome is not None:
                self.status.setText(outcome)
                self.pending = None
                # Let firmware finish its following lane-mask log line.
                self.query_until = time.monotonic() + 0.2

    def save_log(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, 'Save visible log', 'elsfp_uart.log', 'Log (*.log);;Text (*.txt)')
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f: f.write(self.log.toPlainText() + '\n')
            except OSError as exc: QtWidgets.QMessageBox.warning(self, 'Save failed', str(exc))

    def closeEvent(self, event):
        self.disconnect('Closed'); event.accept()

if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    camo_path = Path(__file__).resolve().with_name('tactical_camo.svg')
    app.setStyleSheet(APP_STYLE.replace('TACTICAL_CAMO', str(camo_path)))
    window = Window(); window.show()
    sys.exit(app.exec_())
