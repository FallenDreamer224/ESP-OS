"""Native prompt review and interactive parameter evolution, with no device I/O."""
from dataclasses import asdict
import json
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QPlainTextEdit,
    QPushButton,QCheckBox,QTabWidget,QTableWidget,QTableWidgetItem,QAbstractItemView,
    QSpinBox,QFormLayout,QGroupBox,QFileDialog,QLineEdit,QHeaderView)

from .advanced import AdvancedConfig, QUALITY
from .pixel_descriptors import AssetDescriptor, SUBTYPES, TRAITS, interpret_prompt, evolve, MAX_DOCUMENT_BYTES


class PixelDesignPage(QWidget):
    """Review a description or genome before applying settings to Advanced Generator.

    Parent integration: connect apply_config(dict) to its config loader, then select
    that tab. Connect source_requested() to seed_from_config(advanced.config()).
    Applying never automatically starts generation or grants device ownership.
    """
    apply_config = Signal(dict)
    source_requested = Signal()
    render_configs = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.source = asdict(AdvancedConfig())
        self.interpretation = None
        self.population = [AssetDescriptor.create(self.source)]
        self.history = []
        layout = QVBoxLayout(self)
        note = QLabel('Design Lab · Windows plans descriptors; the ESP32 renders selected designs. No image pixels are generated here. Apply settings, review them in Advanced Generator, then generate explicitly.')
        note.setWordWrap(True)
        layout.addWidget(note)
        top = QHBoxLayout()
        self.title = QLineEdit('Procedural asset')
        self.title.setMaxLength(80)
        top.addWidget(QLabel('Asset title'))
        top.addWidget(self.title,1)
        source = QPushButton('Use Advanced Generator settings')
        source.setToolTip('Copy the current complete settings as the prompt baseline and evolution parent. No device request.')
        source.clicked.connect(lambda:self.source_requested.emit())
        top.addWidget(source)
        layout.addLayout(top)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs,1)
        self._prompt_tab()
        self._evolution_tab()
        self.notice = QLabel('Ready · offline parameter interpretation and descriptor planning')
        self.notice.setWordWrap(True)
        layout.addWidget(self.notice)
        self._refresh_population()

    def _prompt_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        help_text = QLabel('Supported English vocabulary only. Example: “Ultra timber cottage, 64x64, warm lighting, transparent background, no outline”. New geometry supports quarter-turn views; articulated knight/robot are explicit asset types. Unsupported words, materials, animation and views are reported for review.')
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        self.prompt = QPlainTextEdit()
        self.prompt.setPlaceholderText('Describe a supported asset, style, quality, dimensions and lighting…')
        self.prompt.setMaximumHeight(120)
        self.prompt.textChanged.connect(self._invalidate_prompt)
        layout.addWidget(self.prompt)
        parse = QPushButton('Interpret supported instructions')
        parse.clicked.connect(self.interpret)
        layout.addWidget(parse)
        self.review = QPlainTextEdit()
        self.review.setReadOnly(True)
        self.review.setPlaceholderText('The complete interpreted configuration and every unsupported instruction appear here before applying.')
        layout.addWidget(self.review,1)
        self.acknowledge = QCheckBox('Apply only the reviewed supported settings; unresolved instructions remain unfulfilled')
        self.acknowledge.setVisible(False)
        self.acknowledge.toggled.connect(self._prompt_ready)
        layout.addWidget(self.acknowledge)
        self.apply_prompt_button = QPushButton('Apply reviewed settings to Advanced Generator')
        self.apply_prompt_button.setEnabled(False)
        self.apply_prompt_button.clicked.connect(self.apply_prompt)
        layout.addWidget(self.apply_prompt_button)
        self.tabs.addTab(page,'Prompt Interpreter')

    def _evolution_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        description = QLabel('Select one or more rows as parents. The first selected row is the elite and supplies locked traits. Breeding creates at most eight compact descriptions, not rendered images. Select an offspring and apply it to render on the actual ESP32.')
        description.setWordWrap(True)
        layout.addWidget(description)
        settings = QHBoxLayout()
        form = QFormLayout()
        self.seed = QSpinBox()
        self.seed.setRange(0,2147483647)
        self.seed.setValue(20)
        form.addRow('Evolution seed',self.seed)
        self.count = QSpinBox()
        self.count.setRange(1,8)
        self.count.setValue(6)
        form.addRow('Population size',self.count)
        self.mutation = QSpinBox()
        self.mutation.setRange(0,100)
        self.mutation.setSuffix('%')
        self.mutation.setValue(35)
        form.addRow('Mutation probability per trait group',self.mutation)
        settings.addLayout(form)
        locks = QGroupBox('Preserve traits from first selected parent')
        locks_layout = QVBoxLayout(locks)
        self.locks = {}
        for name in TRAITS:
            check = QCheckBox(name)
            check.setChecked(name in ('Structure','Style / detail'))
            self.locks[name] = check
            locks_layout.addWidget(check)
        settings.addWidget(locks)
        layout.addLayout(settings)
        self.table = QTableWidget(0,7)
        self.table.setHorizontalHeaderLabels(['Asset','Identity','Generation','Structure seed','Material seed','Decoration seed','Quality'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        layout.addWidget(self.table,1)
        buttons = QGridLayout()
        for index,(label,action) in enumerate([('Breed selected parents',self.breed),('Restore prior population',self.restore),
                             ('Apply selected design',self.apply_selected),('Save selected descriptor',self.save_descriptor),
                             ('Load descriptor',self.load_descriptor),('Render selected designs on ESP32',self.render_selected)]):
            button = QPushButton(label)
            button.clicked.connect(action)
            buttons.addWidget(button,index//3,index%3)
        layout.addLayout(buttons)
        self.tabs.addTab(page,'Evolution Lab')

    def seed_from_config(self, config):
        try:
            descriptor = AssetDescriptor.create(config,self.title.text())
            self.source = descriptor.config
            self._remember()
            self.population = [descriptor]
            self._refresh_population()
            self._invalidate_prompt()
            self.notice.setText('Copied Advanced Generator settings · original procedural identity retained; no device request')
        except (ValueError,TypeError) as error:
            self.notice.setText(str(error))

    def _invalidate_prompt(self):
        self.interpretation = None
        self.apply_prompt_button.setEnabled(False)
        self.acknowledge.setChecked(False)
        self.acknowledge.setVisible(False)
        self.review.clear()

    def interpret(self):
        try:
            self.interpretation = interpret_prompt(self.prompt.toPlainText(),self.source)
            self.review.setPlainText(json.dumps(self.interpretation.to_dict(),indent=2))
            self.acknowledge.setChecked(False)
            self.acknowledge.setVisible(not self.interpretation.complete)
            self._prompt_ready()
            self.notice.setText('Review required: unsupported/conflicting instructions were not fulfilled' if not self.interpretation.complete else 'Interpretation complete within the supported vocabulary · inspect settings before applying')
        except (ValueError,TypeError) as error:
            self.interpretation = None
            self.apply_prompt_button.setEnabled(False)
            self.notice.setText(str(error))

    def _prompt_ready(self):
        self.apply_prompt_button.setEnabled(self.interpretation is not None and (self.interpretation.complete or self.acknowledge.isChecked()))

    def apply_prompt(self):
        if self.interpretation is None or not (self.interpretation.complete or self.acknowledge.isChecked()):
            return
        self.apply_config.emit(dict(self.interpretation.config))
        self.notice.setText('Applied reviewed supported settings · choose Generate on ESP32 in Advanced Generator')

    def _selected(self):
        indexes = sorted({index.row() for index in self.table.selectionModel().selectedRows()})
        if not indexes:
            raise ValueError('Select at least one descriptor row')
        return [self.population[index] for index in indexes]

    def _remember(self):
        self.history.append(tuple(self.population))
        self.history = self.history[-32:]

    def _refresh_population(self):
        self.table.setRowCount(len(self.population))
        for row,descriptor in enumerate(self.population):
            config = descriptor.config
            values = (SUBTYPES[config['kind']][config['subtype']],descriptor.identity[:12],
                      str(descriptor.generation),str(config['structure']),str(config['materialSeed']),str(config['decor']),QUALITY[config['quality']])
            for column,value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(descriptor.title + '\n' + descriptor.identity)
                self.table.setItem(row,column,item)
        if self.population:
            self.table.selectRow(0)

    def breed(self):
        try:
            parents = self._selected()
            population = evolve(parents,self.seed.value(),self.count.value(),
                                [name for name,check in self.locks.items() if check.isChecked()],self.mutation.value())
            self._remember()
            self.population = population
            self._refresh_population()
            distinct = len({item.identity for item in population})
            self.notice.setText(f'Planned {len(population)} descriptors / {distinct} distinct identities; first row preserves the elite. No images rendered yet.')
        except (ValueError,TypeError) as error:
            self.notice.setText(str(error))

    def restore(self):
        if not self.history:
            self.notice.setText('No prior population in this session')
            return
        self.population = list(self.history.pop())
        self._refresh_population()
        self.notice.setText('Restored prior descriptor population')

    def apply_selected(self):
        try:
            descriptor = self._selected()[0]
            self.apply_config.emit(descriptor.config)
            self.notice.setText('Applied selected design · choose Generate on ESP32 to render it')
        except ValueError as error:
            self.notice.setText(str(error))

    def render_selected(self):
        try:self.render_configs.emit([descriptor.config for descriptor in self._selected()])
        except ValueError as error:self.notice.setText(str(error))

    def save_descriptor(self):
        try:
            selected = self._selected()
            descriptor = AssetDescriptor.create(selected[0].config,self.title.text(),selected[0].generation,selected[0].parents)
            name,_ = QFileDialog.getSaveFileName(self,'Save inert procedural descriptor','','PixelForge asset (*.pfasset.json)')
            if name:
                Path(name).write_text(descriptor.dumps(),encoding='utf-8')
                self.notice.setText('Saved descriptor; no image data, credentials or executable content included')
        except (ValueError,OSError) as error:
            self.notice.setText(str(error))

    def load_descriptor(self):
        name,_ = QFileDialog.getOpenFileName(self,'Load inert procedural descriptor','','PixelForge asset (*.json)')
        if not name:
            return
        try:
            path = Path(name)
            if path.stat().st_size > MAX_DOCUMENT_BYTES:
                raise ValueError('Descriptor exceeds 32 KiB')
            descriptor = AssetDescriptor.loads(path.read_text(encoding='utf-8'))
            self._remember()
            self.population = [descriptor]
            self.source = descriptor.config
            self.title.setText(descriptor.title)
            self._refresh_population()
            self._invalidate_prompt()
            self.notice.setText('Loaded and validated descriptor · explicit apply and generation still required')
        except (ValueError,OSError,UnicodeError) as error:
            self.notice.setText(str(error))
