import re
from PyQt5 import QtWidgets
import commands as cmd
from cmd_page import CommandPage


class MsmPage(CommandPage):
    POWER_MODES = {0: 'Unknown', 1: 'Low', 2: 'High'}

    def __init__(self):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)

        status_group = QtWidgets.QGroupBox('MSM Status')
        status_layout = QtWidgets.QVBoxLayout(status_group)
        self.observed = QtWidgets.QLabel('Current state: —')
        status_layout.addWidget(self.observed)
        status_layout.addWidget(self.button('Refresh MSM status', cmd.GET_MSM_STATUS))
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

        signal_group = QtWidgets.QGroupBox('Signal Simulation')
        grid = QtWidgets.QGridLayout(signal_group)
        signal_description = QtWidgets.QLabel(
            'Simulate a state-machine input. The MSM still decides whether a transition is valid.')
        signal_description.setWordWrap(True)
        grid.addWidget(signal_description, 0, 0, 1, 3)
        self.inputs = {}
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
            grid.addWidget(QtWidgets.QLabel(label), row, 0)
            grid.addWidget(value, row, 1)
            grid.addWidget(self.button('Apply signal', cmd.MSM_SIGNALS[field],
                                        value=value.currentData), row, 2)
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
