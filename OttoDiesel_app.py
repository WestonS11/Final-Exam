#region imports
from OttoDiesel_GUI import Ui_Form
from PyQt5 import uic
import sys
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtGui
from Otto import ottoCycleController
from Diesel import dieselCycleController
from Dual import dualCycleController
from Air import *

#these imports are necessary for drawing a matplot lib graph on my GUI
#no simple widget for this exists in QT Designer, so I have to add the widget in code.
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
#endregion

class MainWindow(qtw.QWidget, Ui_Form):
    def __init__(self):
        """MainWindow constructor"""
        super().__init__()
        self.setupUi(self)
        # Main UI code goes here
        self.calculated=False

        #creating a canvas to draw a figure for the otto cycle
        self.figure=Figure(figsize=(8,8),tight_layout=True, frameon=True, facecolor='none')
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot()
        self.main_VerticalLayout.addWidget(self.canvas)

        self.add_dual_widgets() #Adding dual cycle widget
        if self.cmb_OttoDiesel.count()<3: #to drop down menu
            self.cmb_OttoDiesel.addItem("Dual cycle")

        #setting up some signals and slots
        self.rdo_Metric.toggled.connect(self.setUnits) #triggered when the state of the radio button changes
        self.btn_Calculate.clicked.connect(self.calcCycle)
        self.cmb_Abcissa.currentIndexChanged.connect(self.doPlot)
        self.cmb_Ordinate.currentIndexChanged.connect(self.doPlot)
        self.chk_LogAbcissa.stateChanged.connect(self.doPlot)
        self.chk_LogOrdinate.stateChanged.connect(self.doPlot)
        self.cmb_OttoDiesel.currentIndexChanged.connect(self.selectCycle)
        # End main ui code

        #create otto and diesel controller objects to work with later
        self.otto = ottoCycleController() #$JES MISSING CODE  # instantiate an ottoCycleController object
        self.diesel = dieselCycleController()   #$JES MISSING CODE # instantiate a dieselCycleController object
        self.dual = dualCycleController() #making dual controller
        self.controller=self.otto
        self.someWidgets=[]

        self.someWidgets+=[self.lbl_THigh, self.lbl_TLow, self.lbl_P0, self.lbl_V0, self.lbl_CR]
        self.someWidgets+=[self.le_THigh, self.le_TLow, self.le_P0, self.le_V0, self.le_CR]
        self.someWidgets+=[self.le_T1, self.le_T2, self.le_T3, self.le_T4]
        self.someWidgets+=[self.lbl_T1Units, self.lbl_T2Units, self.lbl_T3Units, self.lbl_T4Units]
        self.someWidgets+=[self.le_PowerStroke, self.le_CompressionStroke, self.le_HeatAdded, self.le_Efficiency]
        self.someWidgets+=[self.lbl_PowerStrokeUnits, self.lbl_CompressionStrokeUnits, self.lbl_HeatInUnits]
        self.someWidgets+=[self.rdo_Metric, self.cmb_Abcissa, self.cmb_Ordinate]
        self.someWidgets+=[self.chk_LogAbcissa, self.chk_LogOrdinate, self.ax, self.canvas]
        #pass some widgets to the controller for both input and output
        self.otto.setWidgets(w=self.someWidgets)
        self.diesel.setWidgets(w=self.someWidgets)
        #Setting up widgets for dual cycle
        self.dualWidgets = self.someWidgets + [self.lbl_Extra, self.le_Extra, self.le_T5, self.lbl_T5Units]
        self.dual.setWidgets(w=self.dualWidgets)
        self.selectCycle()
        #show the form
        self.show()

    def add_dual_widgets(self):
        """Creating the widgets for dual cycle, written with the help of Gemini AI"""
        font = QtGui.QFont()
        font.setPointSize(12)
        #inputs
        self.lbl_Extra = qtw.QLabel(self.gb_Input)
        self.lbl_Extra.setFont(font)
        self.lbl_Extra.setText("Cutoff Ratio:")
        self.gridLayout.addWidget(self.lbl_Extra, 5, 0, 1, 1)
        self.le_Extra = qtw.QLineEdit(self.gb_Input)
        self.le_Extra.setFont(font)
        self.le_Extra.setMaximumWidth(200)
        self.le_Extra.setText("1.2")
        self.gridLayout.addWidget(self.le_Extra, 5, 1, 1, 1)
        #output
        self.lbl_T5 = qtw.QLabel(self.gb_Output)
        self.lbl_T5.setFont(font)
        self.lbl_T5.setText("T5")
        self.grid_Output.addWidget(self.lbl_T5, 5, 0, 1, 1)

        self.le_T5 = qtw.QLineEdit(self.gb_Output)
        self.le_T5.setFont(font)
        self.le_T5.setEnabled(False)
        self.le_T5.setMaximumWidth(200)
        self.grid_Output.addWidget(self.le_T5, 5, 1, 1, 1)

        self.lbl_T5Units=qtw.QLabel(self.gb_Output)
        self.lbl_T5Units.setFont(font)
        self.grid_Output.addWidget(self.lbl_T5Units, 5, 2, 1, 1)


    def clamp(self, val, low, high):
        if self.isfloat(val):
            val=float(val)
            if val>high:
                return float(high)
            if val <low:
                return float(low)
            return val
        return float(low)

    def isfloat(self,value):
        '''
        This function is a check to verify that a string can be converted to a float
        :return:
        '''
        if value=='NaN':return False
        try:
            float(value)
            return True
        except ValueError:
            return False

    def doPlot(self):
        self.controller.updateView()

    def selectCycle(self): #Checking which cycle, written with the help of Gemini AI
        idx = self.cmb_OttoDiesel.currentIndex()
        if idx==0: #Otto condition
            self.controller = self.otto
            self.gb_Input.setTitle('Input for Air Standard Otto Cycle:')
            self.le_THigh.setText("3600")
            self.le_TLow.setText("500")
            self.le_P0.setText("1")
            self.le_V0.setText("0.02")
            self.le_CR.setText("8")
        elif idx==1: #Diesel condition
            self.controller=self.diesel
            self.gb_Input.setTitle('Input for Air Standard Diesel Cycle:')
            self.le_THigh.setText("1.5")
            self.le_TLow.setText("500")
            self.le_P0.setText("1")
            self.le_V0.setText("0.02")
            self.le_CR.setText("8")
        else: #Dual condition
            self.controller=self.dual
            self.gb_Input.setTitle('Input for Air Standard Dual Cycle:')
            self.le_THigh.setText("2.0")
            self.le_TLow.setText("500")
            self.le_P0.setText("1")
            self.le_V0.setText("0.02")
            self.le_CR.setText("8")
            self.le_Extra.setText("1.2")
        is_dual=(idx==2)
        self.lbl_Extra.setVisible(is_dual)
        self.le_Extra.setVisible(is_dual)
        self.lbl_T5.setVisible(is_dual)
        self.le_T5.setVisible(is_dual)
        self.lbl_T5Units.setVisible(is_dual)
        self.controller.updateView()

    def setUnits(self):
        self.controller.updateView()

    def calcCycle(self):
        '''
        This is called when the calculate button is clicked
        :return: nothing
        '''
        #calculate the cycle efficiency (and states 1,2,3,4)
        self.controller.calc()
        #$JES MISSING CODE call the calc function of the controller


#if this module is being imported, this won't run. If it is the main module, it will run.
if __name__== '__main__':
    app = qtw.QApplication(sys.argv)
    mw = MainWindow()
    mw.setWindowTitle('Otto/ Diesel/ Dual Cycle Calculator')
    sys.exit(app.exec())