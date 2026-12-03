import re
from PyQt5 import QtCore, QtWidgets
import commands as cmd
from cmd_page import CommandPage


class MsmPage(CommandPage):
    POWER_MODES = {0: 'Unknown', 1: 'Low', 2: 'High'}
    SIGNAL_LED_COLORS = {
        'reset': '#e2a83b',
        'lowpower': '#8ac6e8',
        'fault': '#ed5a5a',
    }

    def __init__(self):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)

        status_group = QtWidgets.QGroupBox('MSM Status')
        status_layout = QtWidgets.QVBoxLayout(status_group)
        self.observed = QtWidgets.QLabel('Current state: —')
        status_layout.addWidget(self.observed)
        status_layout.addWidget(self.button('Refresh MSM status', cmd.GET_MSM_STATUS))
        refresh_all = QtWidgets.QPushButton('Refresh all signals')
        refresh_all.clicked.connect(self.refresh_all_signals)
        self.tx_buttons.append(refresh_all)
        status_layout.addWidget(refresh_all)
        layout.addWidget(status_group)

        force_group = QtWidgets.QGroupBox('Internal State Test')
        force_layout = QtWidgets.QGridLayout(force_group)
        description = QtWidgets.QLabel(
            'For internal testing only. This bypasses normal MSM transition rules.')
        description.setWordWrap(True)
        force_layout.addWidget(description, 0, 0, 1, 3)
        self.state = QtWidgets.QComboBox()
        for number, name in enumerate(cmd.MSM_STATES):
            self.state.addItem(f'{number} — {name}', number)
        force_layout.addWidget(QtWidgets.QLabel('Target state'), 1, 0)
        force_layout.addWidget(self.state, 1, 1)
        force_state = self.button('Force state', cmd.SET_MSM_STATE,
                                  value=self.state.currentData)
        force_state.clicked.connect(self.record_forced_state)
        force_layout.addWidget(force_state, 1, 2)
        layout.addWidget(force_group)

        signal_group = QtWidgets.QGroupBox('MSM Signals')
        grid = QtWidgets.QGridLayout(signal_group)
        signal_description = QtWidgets.QLabel(
            'Send a normal state-machine input. The MSM decides whether a transition is valid.')
        signal_description.setWordWrap(True)
        grid.addWidget(signal_description, 0, 0, 1, 4)
        self.inputs = {}
        self.signal_leds = {}
        fields = (
            ('reset', 'Software reset request', ('Inactive (0)', 'Active (1)')),
            ('lowpower', 'Host LowPwrS', ('Deasserted (0)', 'Asserted (1)')),
            ('fault', 'Safety fault active', ('Inactive (0)', 'Active (1)')),
        )
        for row, (field, label, values) in enumerate(fields, 1):
            value = QtWidgets.QComboBox()
            for number, text in enumerate(values):
                value.addItem(text, number)
            self.inputs[field] = value
            field_label = QtWidgets.QLabel(label)
            led = QtWidgets.QLabel()
            led.setFixedSize(13, 13)
            led.setToolTip('Read from firmware')
            self.signal_leds[field] = led
            self._set_signal_led(field, False)
            label_layout = QtWidgets.QHBoxLayout()
            label_layout.setContentsMargins(0, 0, 0, 0)
            label_layout.addWidget(field_label)
            label_layout.addStretch()
            label_layout.addWidget(led)
            label_widget = QtWidgets.QWidget()
            label_widget.setLayout(label_layout)
            grid.addWidget(label_widget, row, 0)
            grid.addWidget(value, row, 1)
            grid.addWidget(self.button('Read', cmd.MSM_READS[field]), row, 2)
            apply = self.button('Apply signal', cmd.MSM_SIGNALS[field],
                                value=value.currentData)
            apply.clicked.connect(
                lambda _checked=False, signal=field, selection=value:
                self._set_signal_led(signal, selection.currentData() != 0))
            grid.addWidget(apply, row, 3)
        layout.addWidget(signal_group)

        path_group = QtWidgets.QGroupBox('State Path')
        path_layout = QtWidgets.QVBoxLayout(path_group)
        path_note = QtWidgets.QLabel(
            'Captured from firmware state-transition messages.')
        path_layout.addWidget(path_note)
        self.path = QtWidgets.QLabel('—')
        self.path.setWordWrap(True)
        self.path.setStyleSheet('font-weight: bold; padding: 6px;')
        path_layout.addWidget(self.path)
        layout.addWidget(path_group)
        layout.addStretch()

        self.path_states = []
        self.signal_refresh_queue = []

    def _set_signal_led(self, field, active):
        color = self.SIGNAL_LED_COLORS[field] if active else '#363b32'
        border = color if active else '#59604f'
        border_width = 2 if active else 1
        self.signal_leds[field].setStyleSheet(
            f'background: {color}; border: {border_width}px solid {border}; border-radius: 6px;')

    def refresh_all_signals(self):
        self.signal_refresh_queue = [
            cmd.GET_MSM_RESET,
            cmd.GET_MSM_LOWPOWER,
            cmd.GET_MSM_FAULT,
        ]
        self._read_next_signal()

    def _read_next_signal(self):
        if self.signal_refresh_queue:
            command = self.signal_refresh_queue.pop(0)
            self.command.emit(command.build(), command.opcode)

    def append_state(self, state):
        if not self.path_states or self.path_states[-1] != state:
            self.path_states.append(state)
            self.path.setText('  →  '.join(self.path_states))

    def record_forced_state(self):
        self.path_states.clear()
        self.path.setText('—')
        self.append_state(cmd.MSM_STATES[self.state.currentData()])

    def receive(self, line):
        # Only display queried state, never treat the selected target as actual state.
        match = re.search(r'\[CMD\] MSM=(\w+) seq=(\d+) power=(\d+)', line)
        if match:
            power = self.POWER_MODES.get(int(match[3]), f'Unknown ({match[3]})')
            self.observed.setText(
                f'Current state: {match[1]}   |   Power: {power}   |   Sequence: {match[2]}')
        elif '[CMD] module: not published' in line:
            self.observed.setText('Current state: not published')

        signal = re.search(r'\[CMD\] MSM (reset|lowpower|fault)=(\d+)', line)
        if signal:
            field, value = signal[1], int(signal[2])
            self.inputs[field].setCurrentIndex(value)
            self._set_signal_led(field, value != 0)
            QtCore.QTimer.singleShot(0, self._read_next_signal)

        transition = re.search(r'\[MSM\]\s+(\w+)\s+->\s+(\w+)', line)
        if transition:
            self.append_state(transition[1])
            self.append_state(transition[2])
            return

        started = re.search(r'\[MSM\]\s+start state=(\w+)', line)
        if started:
            self.append_state(started[1])

    def reset(self):
        self.observed.setText('Current state: —')
        self.clear_path()

    def clear_path(self):
        self.path_states.clear()
        self.path.setText('—')
