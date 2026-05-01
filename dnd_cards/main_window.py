"""Main application window.

Assembles the sidebar (card bank), editor panel, and action buttons.
Handles save/load/delete/export orchestration.
"""

import os
import json
from pathlib import Path

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox, QComboBox,
)
from PyQt5.QtCore import Qt

from dnd_cards.models import Card, CardTemplate, TemplateRegistry
from dnd_cards.rendering import render_card
from dnd_cards.storage import CardStore
from dnd_cards.export import export_individual, export_a4_sheet
from dnd_cards.widgets import CardEditor, ExportDialog


class MainWindow(QMainWindow):
    def __init__(self, registry: TemplateRegistry, store: CardStore):
        super().__init__()
        self.registry = registry
        self.store = store

        self.setWindowTitle("D&D Card Creator")
        self.setMinimumSize(900, 600)

        # Default to the first registered template
        self._current_template = registry.list_templates()[0]

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # -- Left sidebar: saved cards --------------------------------------
        sidebar = QVBoxLayout()
        sidebar_label = QLabel("Saved Cards")
        sidebar_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        sidebar.addWidget(sidebar_label)

        self.card_list = QListWidget()
        self.card_list.setMaximumWidth(200)
        self.card_list.itemDoubleClicked.connect(self._load_selected)
        sidebar.addWidget(self.card_list)

        # Template selector
        tpl_row = QHBoxLayout()
        tpl_row.addWidget(QLabel("Template:"))
        self.template_combo = QComboBox()
        for tpl in registry.list_templates():
            self.template_combo.addItem(tpl.display_name, tpl.template_id)
        self.template_combo.currentIndexChanged.connect(self._template_selected)
        tpl_row.addWidget(self.template_combo)
        sidebar.addLayout(tpl_row)

        btn_sidebar = QHBoxLayout()
        btn_new = QPushButton("New")
        btn_new.clicked.connect(self._new_card)
        btn_load = QPushButton("Load")
        btn_load.clicked.connect(self._load_selected)
        btn_del = QPushButton("Delete")
        btn_del.clicked.connect(self._delete_card)
        btn_sidebar.addWidget(btn_new)
        btn_sidebar.addWidget(btn_load)
        btn_sidebar.addWidget(btn_del)
        sidebar.addLayout(btn_sidebar)

        main_layout.addLayout(sidebar)

        # -- Center: card editor --------------------------------------------
        blank = self._current_template.create_blank_card()
        self.editor = CardEditor(blank, self._current_template)
        main_layout.addWidget(self.editor, stretch=1)

        # -- Right: action buttons ------------------------------------------
        right_btns = QVBoxLayout()
        right_btns.addStretch()

        btn_save = QPushButton("Save Card")
        btn_save.setStyleSheet("font-size: 14px; padding: 8px;")
        btn_save.clicked.connect(self._save_card)

        btn_save_as = QPushButton("Save As...")
        btn_save_as.clicked.connect(self._save_card_as)

        btn_export = QPushButton("Export PDF...")
        btn_export.setStyleSheet("font-size: 14px; padding: 8px;")
        btn_export.clicked.connect(self._export)

        right_btns.addWidget(btn_save)
        right_btns.addWidget(btn_save_as)
        right_btns.addWidget(btn_export)

        main_layout.addLayout(right_btns)

        self._refresh_card_list()

    # -- Card list ----------------------------------------------------------

    def _refresh_card_list(self):
        self.card_list.clear()
        for name, path in self.store.list_cards():
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, str(path))
            self.card_list.addItem(item)

    # -- Template selection -------------------------------------------------

    def _template_selected(self, index: int):
        template_id = self.template_combo.itemData(index)
        template = self.registry.get(template_id)
        self._current_template = template
        self.editor.set_template(template)

    # -- Card actions -------------------------------------------------------

    def _new_card(self):
        self.editor.new_card()

    def _load_selected(self):
        item = self.card_list.currentItem()
        if not item:
            return
        path = Path(item.data(Qt.UserRole))
        card = self.store.load(path)
        template = self.registry.get(card.template_id)
        self._current_template = template

        # Sync combo box without triggering set_template
        self.template_combo.blockSignals(True)
        idx = self.template_combo.findData(template.template_id)
        if idx >= 0:
            self.template_combo.setCurrentIndex(idx)
        self.template_combo.blockSignals(False)

        self.editor.load_card(card, template, filepath=str(path))

    def _delete_card(self):
        item = self.card_list.currentItem()
        if not item:
            return
        path = Path(item.data(Qt.UserRole))
        reply = QMessageBox.question(
            self, "Delete Card",
            f"Delete '{item.text()}'?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.store.delete(path)
            if self.editor.current_file == str(path):
                self.editor.current_file = None
            self._refresh_card_list()

    # -- Save ---------------------------------------------------------------

    def _save_card(self):
        if self.editor.current_file:
            self._write_save(Path(self.editor.current_file))
        else:
            self._save_card_as()

    def _save_card_as(self):
        suggested = self.store.suggest_path(self.editor.card)
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Save Card", str(suggested), "JSON Files (*.json)"
        )
        if filepath:
            self._write_save(Path(filepath))

    def _write_save(self, path: Path):
        self.store.save(self.editor.card, path)
        self.editor.current_file = str(path)
        self._refresh_card_list()
        self.statusBar().showMessage(f"Saved: {path.name}", 3000)

    # -- Export -------------------------------------------------------------

    def _export(self):
        card_entries = self.store.list_cards()
        if not card_entries:
            QMessageBox.information(self, "Export", "No saved cards to export.")
            return

        dlg = ExportDialog(card_entries, self)
        result = dlg.exec_()
        if result == 0:
            return

        selected_paths = dlg.selected_files()
        if not selected_paths:
            return

        cards_and_templates = []
        for p in selected_paths:
            card = self.store.load(Path(p))
            template = self.registry.get(card.template_id)
            cards_and_templates.append((card, template, Path(p).stem))

        pixmaps = [render_card(c, t) for c, t, _ in cards_and_templates]
        names = [name for _, _, name in cards_and_templates]

        if result == 1:
            out_dir = QFileDialog.getExistingDirectory(self, "Select Output Directory")
            if not out_dir:
                return
            count = export_individual(pixmaps, names, Path(out_dir))
            QMessageBox.information(self, "Export", f"Exported {count} card(s) to {out_dir}")

        elif result == 2:
            pdf_path, _ = QFileDialog.getSaveFileName(
                self, "Export A4 PDF", "cards_a4.pdf", "PDF Files (*.pdf)"
            )
            if not pdf_path:
                return
            count = export_a4_sheet(pixmaps, Path(pdf_path))
            QMessageBox.information(self, "Export", f"Exported {count} card(s) to A4 PDF")
