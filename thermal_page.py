import re
from PyQt5 import QtWidgets
import commands as cmd
from cmd_page import CommandPage


class ThermalPage(CommandPage):
    """Development telemetry injection and readback for two TECs plus module sensor."""

    def __init__(self):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)

        status = QtWidgets.QGroupBox('Thermal telemetry')
        status_layout = QtWidgets.QFormLayout(status)
        self.tec_status = []
        for index in range(2):
            label = QtWidgets.QLabel('Temperature: —   Current: —')
            self.tec_status.append(label)
            status_layout.addRow(f'TEC {index + 1}', label)
        self.module_status = QtWidgets.QLabel('—')
        status_layout.addRow('Module temperature', self.module_status)
        status_layout.addRow(self.button('Refresh thermal status', cmd.GET_THERMAL_STATUS))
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
        module_layout.addWidget(self.module_temperature)
        module_layout.addWidget(self.button('Send module temperature', cmd.SET_MODULE_TEMPERATURE,
                                            value=self.module_temperature.value))
        layout.addWidget(module_controls)
        layout.addStretch()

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
        grid.addWidget(temperature, 0, 1)
        grid.addWidget(self.button('Send temperature', cmd.SET_TEC_TEMPERATURE,
                                   tec=str(tec_number), value=temperature.value), 1, 0, 1, 2)
        grid.addWidget(QtWidgets.QLabel('Current'), 2, 0)
        grid.addWidget(current, 2, 1)
        grid.addWidget(self.button('Send current', cmd.SET_TEC_CURRENT,
                                   tec=str(tec_number), value=current.value), 3, 0, 1, 2)
        return controls

    def receive(self, line):
        tec = re.search(r'\[CMD\] TEC([12]): temp=(--|-?\d+ mdegC) current=(--|-?\d+ mA)', line)
        if tec:
            index = int(tec[1]) - 1
            self.tec_status[index].setText(f'Temperature: {tec[2]}   Current: {tec[3]}')
            return
        module = re.search(r'\[CMD\] Module temperature=(--|-?\d+ mdegC)', line)
        if module:
            self.module_status.setText(module[1])

    def reset(self):
        for label in self.tec_status:
            label.setText('Temperature: —   Current: —')
        self.module_status.setText('—')
