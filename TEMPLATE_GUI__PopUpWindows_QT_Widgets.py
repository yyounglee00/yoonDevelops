from Qt import QtWidgets, QtCore, QtGui
import random

def GetRunParameters():
    return {}  # Return an empty dictionary or the required parameters


class Windows_Gui_Example(QtWidgets.QMainWindow):
    def __init__(self, parent=None):
        super(Windows_Gui_Example, self).__init__(parent, QtCore.Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Windows Gui Example")
        self.resize(500, 800)
        self._init_ui()

    def _init_ui(self):
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu('&File')
        exit_action = QtWidgets.QAction('Exit', self)
        file_menu.addAction(exit_action)
        exit_action.triggered.connect(self.close)
        
        self.central_widget = CentralWidget(self)
        self.setCentralWidget(self.central_widget)

class CentralWidget(QtWidgets.QWidget):
    def __init__(self, parent):
        super(CentralWidget, self).__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        main_layout = QtWidgets.QVBoxLayout(self)
        sections = ['Copy | Paste', 'Align | Append', 'Store | Restore', 'Extend | Shorten', 'Utilities', 'Debug']
        
        
        for section in sections:
            group_box = QtWidgets.QGroupBox(section)
            if section == 'Copy | Paste':
                group_box.setLayout(self._copy_paste_widget())
            if section == "Align | Append":
                group_box.setLayout(self._align_append_widget())
            if section == "Store | Restore":
                group_box.setLayout(self._store_restore_widget())
            if section == "Extend | Shorten":
                group_box.setLayout(self._text_widget())
            
            main_layout.addWidget(group_box)
            

    def _copy_paste_widget(self):
        main_layout = QtWidgets.QVBoxLayout()
        source_info_layout = QtWidgets.QGridLayout()
        
        self.source = QtWidgets.QLineEdit()
        self.start = QtWidgets.QLineEdit()
        self.stop = QtWidgets.QLineEdit()
        
        self.source.setReadOnly(True)
        self.start.setReadOnly(True)
        self.stop.setReadOnly(True)
        
        self.copy_btn = QtWidgets.QPushButton('Copy')
        self.paste_btn = QtWidgets.QPushButton('Paste')
        self.paste_btn.setEnabled(False)

        source_info_layout.addWidget(QtWidgets.QLabel('Source:'), 0, 0)
        source_info_layout.addWidget(self.source, 1, 0, 1, 0)
        
        source_info_layout.addWidget(QtWidgets.QLabel('Start:'), 2, 0)
        source_info_layout.addWidget(QtWidgets.QLabel('Stop:'), 2, 1)
        
        source_info_layout.addWidget(self.stop, 3, 1)
        source_info_layout.addWidget(self.start, 3, 0)
        
        source_info_layout.addWidget(self.copy_btn, 4, 0)
        source_info_layout.addWidget(self.paste_btn, 4, 1)
        
        main_layout.addLayout(source_info_layout)

        return main_layout
        
    def _align_append_widget(self):
        main_layout = QtWidgets.QVBoxLayout()
        align_and_append_layout = QtWidgets.QGridLayout()
        
        self.add_line = QtWidgets.QLineEdit()
        
        self.add_line.setReadOnly(True)
        
        self.option_01 = QtWidgets.QRadioButton("option1")
        self.option_02 = QtWidgets.QRadioButton("option2")
        self.option_03 = QtWidgets.QRadioButton('option3')
        self.option_04 = QtWidgets.QRadioButton('option4')
        
        self.option_01.setChecked(True)
        
        step_01 = QtWidgets.QPushButton("Step 01 Button")
        step_02 = QtWidgets.QPushButton("Step 02 Button")
        step_03 = QtWidgets.QPushButton("Final Button")
        
        
        step_01.clicked.connect(self._step_01_function)
        self.option_01.toggled.connect(self._option_01_function)

        line_break = QtWidgets.QFrame()
        line_break.setFrameShape(QtWidgets.QFrame.HLine)
        line_break.setFrameShadow(QtWidgets.QFrame.Sunken)
        
        align_and_append_layout.addWidget(step_01, 0,0,1,4)
        align_and_append_layout.addWidget(self.add_line,1,0,1,4)
        align_and_append_layout.addWidget(self.option_01,2,0)
        align_and_append_layout.addWidget(self.option_02,2,1)
        align_and_append_layout.addWidget(self.option_03,2,2)
        align_and_append_layout.addWidget(self.option_04,2,3)
        align_and_append_layout.addWidget(step_02, 3,0,1,4)
        align_and_append_layout.addWidget(line_break, 4, 0, 1, 4)
        align_and_append_layout.addWidget(step_03, 5, 0, 1, 4)
        
        main_layout.addLayout(align_and_append_layout)
        
        return main_layout
        
    def _step_01_function(self):
        print "this is step 01!"
        return
    def _option_01_function(self):
        print "option 01 selected"
        return
    
    def _store_restore_widget(self):
        main_layout = QtWidgets.QVBoxLayout()
        store_and_restore_layout = QtWidgets.QGridLayout()
        
        # list boxes?
        self.states = QtWidgets.QListWidget()
        self.states.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.states.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.states.itemDoubleClicked.connect(self._rename_state)

        store_snapshot = QtWidgets.QPushButton('Store Snapshot')
        restore_snapshot = QtWidgets.QPushButton('Restore Snapshot')
        
        store_and_restore_layout.addWidget(self.states, 0, 0, 1, 4)
        store_and_restore_layout.addWidget(store_snapshot, 1, 0, 1, 2)
        store_and_restore_layout.addWidget(restore_snapshot, 1, 2, 1, 2)
        
        main_layout.addLayout(store_and_restore_layout)
        
        return main_layout
    
    def _rename_state(self):
        updated_name = self.present_rename_state_dialog(self.states.currentItem().text())
        
    def present_rename_state_dialog(self, current_state_name):
        window = QtWidgets.QInputDialog()

        title = 'Update:'
        description = 'Please update your state!'

        updated_name, result = window.getText(self, title, description, text=current_state_name)

        if result:
            return updated_name
    
    def _text_widget(self):
        main_layout = QtWidgets.QVBoxLayout()
        test_layout = QtWidgets.QGridLayout()
        
        test_widget_01 = QtWidgets.QTreeView()
        tree_model = self._create_tree_model()
        test_widget_01.setModel(tree_model)
        test_widget_01.expandAll()
        
        test_widget_02 = QtWidgets.QTableView()
        table_model = self._create_table_model()
        test_widget_02.setModel(table_model)
        
        test_layout.addWidget(test_widget_01, 0, 0, 1, 4)
        test_layout.addWidget(test_widget_02, 1, 0, 1, 4)
        
        main_layout.addLayout(test_layout)
        return main_layout
    
    def _create_tree_model(self):
        """Creates and returns a QStandardItemModel for QTreeView."""
        model = QtGui.QStandardItemModel()
        model.setHorizontalHeaderLabels([u"Category", u"Value"])  # Unicode for Python 2

        # Adding parent items with children
        for i in range(1):
            parent_item = QtGui.QStandardItem(u"Category {}".format(i + 1))
            parent_value = QtGui.QStandardItem(str(random.randint(0, 10)))

            for j in range(random.randint(1, 2)):  # Random number of children
                child_item = QtGui.QStandardItem(u"Item {}.{}".format(i + 1, j + 1))
                child_value = QtGui.QStandardItem(str(random.randint(11, 99)))
                parent_item.appendRow([child_item, child_value])

            model.appendRow([parent_item, parent_value])

        return model
        
    def _create_table_model(self):
        """Creates and returns a QStandardItemModel for QTableView."""
        model = QtGui.QStandardItemModel(2, 3)  # 5 rows, 3 columns
        model.setHorizontalHeaderLabels(["Name", "Age", "Score"])

        for row in range(5):
            name_item = QtGui.QStandardItem(u"Person {}".format(row + 1))
            age_item = QtGui.QStandardItem(str(random.randint(18, 60)))
            score_item = QtGui.QStandardItem(str(random.randint(50, 100)))

            model.setItem(row, 0, name_item)
            model.setItem(row, 1, age_item)
            model.setItem(row, 2, score_item)

        return model
    
WINDOW = None


def Run(params=None):
    global WINDOW
    if WINDOW is None:
        WINDOW = Windows_Gui_Example()
    WINDOW.show()

