import re
from PyQt5 import QtCore, QtWidgets
import commands as cmd
from cmd_page import CommandPage


class ThermalPage(CommandPage):
    """Development telemetry injection and readback for two TECs plus module sensor."""

    refresh_requested = QtCore.pyqtSignal()
    TEMP_LIMIT_HINT = 'Warning ≥ 70.0°C  |  Alarm ≥ 80.0°C'
    CURRENT_LIMIT_HINT = 'Warning ≥ 1200 mA  |  Alarm ≥ 1500 mA'

    def __init__(self):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)

        status = QtWidgets.QGroupBox('Thermal telemetry')
        status_layout = QtWidgets.QFormLayout(status)
        self.tec_status = []
        self.tec_values = [{'temperature': '—', 'current': '—'} for _ in range(2)]
        for index in range(2):
            label = QtWidgets.QLabel('Temperature: —   Current: —')
            self.tec_status.append(label)
            status_layout.addRow(f'TEC {index + 1}', label)
        self.module_status = QtWidgets.QLabel('—')
        status_layout.addRow('Module temperature', self.module_status)
        refresh_all = QtWidgets.QPushButton('Refresh all thermal')
        refresh_all.setObjectName('actionButton')
        refresh_all.clicked.connect(self.refresh_requested.emit)
        self.tx_buttons.append(refresh_all)
        status_layout.addRow(refresh_all)
        layout.addWidget(status)

        tec_controls = QtWidgets.QHBoxLayout()
        tec_controls.addWidget(self._create_tec_controls(1))
        tec_controls.addWidget(self._create_tec_controls(2))
        layout.addLayout(tec_controls)

        module_controls = QtWidgets.QGroupBox('Module temperature input')
        module_layout = QtWidgets.QHBoxLayout(module_controls)
        self.module_temperature = QtWidgets.QSpinBox()
        self.module_temperature.setRange(*cmd.SET_MODULE_TEMPERATURE.value_range)
        self.module_temperature.setSuffix(' mdegC')
        module_layout.addWidget(QtWidgets.QLabel('Temperature'))
        module_layout.addWidget(self._input_with_limit(
            self.module_temperature, self.TEMP_LIMIT_HINT,
            'Input unit: mdegC. 70000 = 70.0°C; 80000 = 80.0°C.'))
        module_layout.addWidget(self.button('Send module temperature', cmd.SET_MODULE_TEMPERATURE,
                                            value=self.module_temperature.value))
        module_layout.addWidget(self.button('Read module temperature', cmd.GET_MODULE_TEMPERATURE))
        layout.addWidget(module_controls)
        layout.addStretch()

    @staticmethod
    def _input_with_limit(input_widget, limit_text, tooltip):
        """Keep the engineering limits next to the value being injected."""
        field = QtWidgets.QWidget()
        field_layout = QtWidgets.QVBoxLayout(field)
        field_layout.setContentsMargins(0, 0, 0, 0)
        field_layout.setSpacing(2)
        input_widget.setToolTip(tooltip)
        hint = QtWidgets.QLabel(limit_text)
        hint.setObjectName('thresholdHint')
        hint.setToolTip(tooltip)
        field_layout.addWidget(input_widget)
        field_layout.addWidget(hint)
        return field

    def _create_tec_controls(self, tec_number):
        """Each physical TEC has fixed controls; no controller selection needed."""
        controls = QtWidgets.QGroupBox(f'Laser TEC {tec_number} telemetry input')
        grid = QtWidgets.QGridLayout(controls)

        temperature = QtWidgets.QSpinBox()
        temperature.setRange(*cmd.SET_TEC_TEMPERATURE.value_range)
        temperature.setSuffix(' mdegC')
        current = QtWidgets.QSpinBox()
        current.setRange(*cmd.SET_TEC_CURRENT.value_range)
        current.setSuffix(' mA')

        grid.addWidget(QtWidgets.QLabel('Temperature'), 0, 0)
        grid.addWidget(self._input_with_limit(
            temperature, self.TEMP_LIMIT_HINT,
            'Input unit: mdegC. 70000 = 70.0°C; 80000 = 80.0°C.'), 0, 1)
        grid.addWidget(self.button('Send temperature', cmd.SET_TEC_TEMPERATURE,
                                   tec=str(tec_number), value=temperature.value), 1, 0, 1, 2)
        grid.addWidget(self.button('Read temperature', cmd.GET_TEC_TEMPERATURE,
                                   tec=str(tec_number)), 1, 2)
        grid.addWidget(QtWidgets.QLabel('Current'), 2, 0)
        grid.addWidget(self._input_with_limit(
            current, self.CURRENT_LIMIT_HINT,
            'Input unit: mA. 1200 mA is warning; 1500 mA is alarm.'), 2, 1)
        grid.addWidget(self.button('Send current', cmd.SET_TEC_CURRENT,
                                   tec=str(tec_number), value=current.value), 3, 0, 1, 2)
        grid.addWidget(self.button('Read current', cmd.GET_TEC_CURRENT,
                                   tec=str(tec_number)), 3, 2)
        return controls

    def receive(self, line):
        tec = re.search(r'\[CMD\] TEC([12]): temp=(--|-?\d+ mdegC) current=(--|-?\d+ mA)', line)
        if tec:
            index = int(tec[1]) - 1
            self.tec_values[index] = {'temperature': tec[2], 'current': tec[3]}
            self._render_tec(index)
            return
        temperature = re.search(r'\[CMD\] TEC([12]) temperature=(--|-?\d+ mdegC)', line)
        if temperature:
            index = int(temperature[1]) - 1
            self.tec_values[index]['temperature'] = temperature[2]
            self._render_tec(index)
            return
        current = re.search(r'\[CMD\] TEC([12]) current=(--|-?\d+ mA)', line)
        if current:
            index = int(current[1]) - 1
            self.tec_values[index]['current'] = current[2]
            self._render_tec(index)
            return
        module = re.search(r'\[CMD\] Module temperature=(--|-?\d+ mdegC)', line)
        if module:
            self.module_status.setText(module[1])

    def _render_tec(self, index):
        values = self.tec_values[index]
        self.tec_status[index].setText(
            f'Temperature: {values["temperature"]}   Current: {values["current"]}')

    def reset(self):
        for label in self.tec_status:
            label.setText('Temperature: —   Current: —')
        self.tec_values = [{'temperature': '—', 'current': '—'} for _ in range(2)]
        self.module_status.setText('—')
