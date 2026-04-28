#region imports
import sys

from scipy.integrate import odeint
from scipy.optimize import minimize
import matplotlib.pyplot as plt
import numpy as np
import math
from PyQt5 import QtWidgets as qtw
from PyQt5 import QtCore as qtc
from PyQt5 import QtGui as qtg

#these imports are necessary for drawing a matplot lib graph on my GUI
#no simple widget for this exists in QT Designer, so I have to add the widget in code.
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
#endregion

#region class definitions
#region specialized graphic items
class MassBlock(qtw.QGraphicsItem):
    def __init__(self, CenterX, CenterY, width=30, height=10, parent=None, pen=None, brush=None, name='CarBody', mass=10):
        super().__init__(parent)
        self.x = CenterX
        self.y = CenterY
        self.pen = pen
        self.brush = brush
        self.width = width
        self.height = height
        self.top = self.y - self.height/2
        self.left = self.x - self.width/2
        self.rect = qtc.QRectF(self.left, self.top, self.width, self.height)
        self.name = name
        self.mass = mass
        self.transformation = qtg.QTransform()
        stTT = self.name +"\nx={:0.3f}, y={:0.3f}\nmass = {:0.3f}".format(self.x, self.y, self.mass)
        self.setToolTip(stTT)

    def boundingRect(self):
        bounding_rect = self.transformation.mapRect(self.rect)
        return bounding_rect

    def paint(self, painter, option, widget=None):
        #self.transformation.reset()
        if self.pen is not None:
            painter.setPen(self.pen)  # Red color pen
        if self.brush is not None:
            painter.setBrush(self.brush)
        painter.drawRect(qtc.QRectF(self.x-self.width/2, self.y-self.height/2,self.width, self.height))
        painter.setPen(qtg.QPen(qtc.Qt.black))
        painter.drawText(int(self.x-10), int(self.y+5), f"m{self.name[-1] if self.name[-1].isdigit() else '1'}")

        #self.top = -self.height/2
        #self.left = -self.width/2
        #self.rect=qtc.QRectF( self.left, self.top, self.width, self.height)
        #painter.drawRect(self.rect)
        #self.transformation.translate(self.x, self.y)
        #self.setTransform(self.transformation)
        #self.transformation.reset()
        # brPen=qtg.QPen()
        # brPen.setWidth(0)
        # painter.setPen(brPen)
        # painter.setBrush(qtc.Qt.NoBrush)
        # painter.drawRect(self.boundingRect())

class Wheel(qtw.QGraphicsItem):
    def __init__(self, CenterX, CenterY, radius=10, parent=None, pen=None, wheelBrush=None, massBrush=None, name='Wheel', mass=10):
        super().__init__(parent)
        self.x = CenterX
        self.y = CenterY
        self.pen = pen
        self.brush = wheelBrush
        self.radius = radius
        self.rect = qtc.QRectF(self.x - self.radius, self.y - self.radius, self.radius*2, self.radius*2)
        self.name = name
        self.mass = mass
        self.transformation = qtg.QTransform()
        stTT = self.name +"\nx={:0.3f}, y={:0.3f}\nmass = {:0.3f}".format(self.x, self.y, self.mass)
        self.setToolTip(stTT)
        self.massBlock = MassBlock(CenterX, CenterY, width=2*radius*0.85, height=radius/3, pen=pen, brush=massBrush, name="m2", mass=mass)

    def boundingRect(self):
        bounding_rect = self.transformation.mapRect(self.rect)
        return bounding_rect
    def addToScene(self, scene):
        scene.addItem(self)
        scene.addItem(self.massBlock)

    def paint(self, painter, option, widget=None):
        #self.transformation.reset()
        if self.pen is not None:
            painter.setPen(self.pen)  # Red color pen
        if self.brush is not None:
            painter.setBrush(self.brush)
            painter.drawEllipse(qtc.QRectF(self.x-self.radius, self.y-self.radius, self.radius*2, self.radius*2))
        #self.rect=qtc.QRectF(-self.radius, -self.radius, self.radius*2, self.radius*2)
        #painter.drawEllipse(self.rect)
        #self.transformation.translate(self.x, self.y)
        #self.setTransform(self.transformation)
        #self.transformation.reset()
        # brPen=qtg.QPen()
        # brPen.setWidth(0)
        # painter.setPen(brPen)
        # painter.setBrush(qtc.Qt.NoBrush)
        # painter.drawRect(self.boundingRect())

#endregion

#region MVC for quarter car model
class CarModel():
    """
    I re-wrote the quarter car model as an object oriented program
    and used the MVC pattern.  This is the quarter car model.  It just
    stores information about the car and results of the ode calculation.
    """
    def __init__(self):
        """
        self.results to hold results of odeint solution
        self.t time vector for odeint and for plotting
        self.tramp is time required to climb the ramp
        self.angrad is the ramp angle in radians
        self.ymag is the ramp height in m
        """
        self.results = []
        self.tmax = 3.0  # limit of timespan for simulation in seconds
        self.t = np.linspace(0, self.tmax, 200)
        self.tramp = 1.0  # time to traverse the ramp in seconds
        self.angrad = 0.1
        self.ymag = 6.0 / (12 * 3.3)  # ramp height in meters.  default is 0.1515 m
        self.yangdeg = 45.0  # ramp angle in degrees.  default is 45
        self.results = None

        #set default values for the properties of the quarter car model
        self.m1 = 450   #$JES MISSING CODE# # mass of car body in kg
        self.m2 = 20    #$JES MISSING CODE#  # mass of wheel in kg
        self.c1 = 4500  #$JES MISSING CODE#  # damping coefficient in N*s/m
        self.k1 = 15000 #$JES MISSING CODE#  # spring constant of suspension in N/m
        self.k2 = 9000  #$JES MISSING CODE#  # spring constant of tire in N/m
        self.v = 120    #$JES MISSING CODE#  # velocity of car in kph

        self.mink1 = 11772  #$JES MISSING CODE#  #If I jack up my car and release the load on the spring, it extends about 3 inches
        self.maxk1 = 23544  #$JES MISSING CODE#  #What would be a good value for a soft spring vs. a stiff spring?
        self.mink2 = 121516 #$JES MISSING CODE#  #Same question for the shock absorber.
        self.maxk2 = 243033 #$JES MISSING CODE#
        self.accel =None
        self.accelMax = 0   #$JES MISSING CODE#
        self.accelLim = 2   #$JES MISSING CODE#
        self.SSE = 0.0

class CarView():
    def __init__(self, args):
        self.input_widgets, self.display_widgets = args
        self.le_m1, self.le_v, self.le_k1, self.le_c1, self.le_m2, self.le_k2, self.le_ang, \
            self.le_tmax, self.chk_IncludeAccel = self.input_widgets

        self.gv_Schematic, self.chk_LogX, self.chk_LogY, self.chk_LogAccel, \
            self.chk_ShowAccel, self.lbl_MaxMinInfo, self.layout_horizontal_main = self.display_widgets

        #Creating widget
        self.tabs = qtw.QTabWidget()

        #Position tab
        self.tab1 = qtw.QWidget()
        self.tab1_layout = qtw.QVBoxLayout(self.tab1)
        self.figure = Figure(tight_layout=True, frameon=True, facecolor='none')
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot()
        self.ax1 = self.ax.twinx()
        self.tab1_layout.addWidget(self.canvas)
        #Force tab
        self.tab2 = qtw.QWidget()
        self.tab2_layout = qtw.QVBoxLayout(self.tab2)
        self.figure_force = Figure(tight_layout=True, frameon=True, facecolor='none')
        self.canvas_force = FigureCanvasQTAgg(self.figure_force)
        self.ax_force = self.figure_force.add_subplot()
        self.tab2_layout.addWidget(self.canvas_force)
        #Adding tabs to widget
        self.tabs.addTab(self.tab1, "Position vs Time")
        self.tabs.addTab(self.tab2, "Force vs Time")
        self.layout_horizontal_main.addWidget(self.tabs)
        self.buildScene()

    def updateView(self, model=None):
        self.le_m1.setText("{:0.2f}".format(model.m1))
        self.le_k1.setText("{:0.2f}".format(model.k1))
        self.le_c1.setText("{:0.2f}".format(model.c1))
        self.le_m2.setText("{:0.2f}".format(model.m2))
        self.le_k2.setText("{:0.2f}".format(model.k2))
        self.le_ang.setText("{:0.2f}".format(model.yangdeg))
        self.le_tmax.setText("{:0.2f}".format(model.tmax))
        stTmp="k1_min = {:0.2f}, k1_max = {:0.2f}\nk2_min = {:0.2f}, k2_max = {:0.2f}\n".format(model.mink1, model.maxk1, model.mink2, model.maxk2)
        stTmp+="SSE = {:0.2f}".format(model.SSE)
        self.lbl_MaxMinInfo.setText(stTmp)
        self.doPlot(model)

    def buildScene(self):
        #create a scene object, coded with the help of Gemini AI
        self.scene = qtw.QGraphicsScene()
        self.scene.setObjectName("MyScene")
        self.scene.setSceneRect(-200, -200, 400, 400)  # xLeft, yTop, Width, Height

        #set the scene for the graphics view object
        self.gv_Schematic.setScene(self.scene)
        #make some pens and brushes for my drawing
        self.setupPensAndBrushes()
        #Car&Wheel
        self.CarBody = MassBlock(0, -120, 120, 40, pen=qtg.QPen(qtc.Qt.black), brush=self.brushMass, name="m1")
        self.Wheel = Wheel(0,50,40, pen=self.penWheel, wheelBrush=self.brushWheel, massBrush=self.brushMass, name="m2")
        self.scene.addItem(self.CarBody)
        self.Wheel.addToScene(self.scene)
        #Ground
        penGround = qtg.QPen(qtc.Qt.black, 3)
        self.scene.addLine(-150, 160, 150, 110, penGround)
        #Spring (k1)
        penSpring = qtg.QPen(qtc.Qt.blue, 2)
        springPath = qtg.QPainterPath()
        start_y, end_y = -100, 30
        springPath.moveTo(-35, start_y)
        #zig zags
        for i, y in enumerate(np.linspace(start_y, end_y, 8)[1:-1]):
            x = -35 + (12 if i%2==0 else -12)
            springPath.lineTo(x, y)
        springPath.lineTo(-35,end_y)
        self.scene.addPath(springPath, penSpring)
        self.scene.addText("k1").setPos(-65, (start_y+end_y)/2 -10)
        #Dashpot (c1)
        penDash=qtg.QPen(qtc.Qt.darkGreen, 2)
        #Piston and cylinder
        self.scene.addLine(35,-100,35,-60,penDash)
        self.scene.addLine(25,-60,45,-60, penDash)
        self.scene.addLine(20,-65,20,-35, penDash)
        self.scene.addLine(50,-65,50,-35,penDash)
        self.scene.addLine(20, -35, 50, -35, penDash)
        self.scene.addLine(35,-35,35,30,penDash)
        self.scene.addText("c1").setPos(55, (start_y+end_y)/2 -10)
        #Tire spring (k2)
        penTire = qtg.QPen(qtc.Qt.red, 2)
        tirePath = qtg.QPainterPath()
        tirePath.moveTo(0,70)
        for i, y in enumerate(np.linspace(70, 110, 6)[1:-1]):
            x = (8 if i%2 ==0 else -8)
            tirePath.lineTo(x,y)
        tirePath.lineTo(0,115)
        self.scene.addPath(tirePath, penTire)
        self.scene.addText("k2").setPos(15,85)
        #Labels
        penLabel = qtg.QPen(qtc.Qt.red, 2)
        self.scene.addLine(-100, -120, -100, -160, penLabel)
        self.scene.addText("x1").setPos(-120,-185)
        self.scene.addLine(-100, 30, -100, -10, penLabel)
        self.scene.addText("x2").setPos(-120, -35)

        #self.scene.addLine(0,0,0,-55,self.penWheel)
        #self.scene.addLine(-150,100,150,100,self.penWheel)
        ##$JES MISSING CODE# #Finish building the scene to look similar to the schematic on the problem assignment

    def setupPensAndBrushes(self):
        self.penWheel = qtg.QPen(qtg.QColor("orange"))
        self.penWheel.setWidth(1)
        self.brushWheel = qtg.QBrush(qtg.QColor.fromHsv(35,255,255, 64))
        self.brushMass = qtg.QBrush(qtg.QColor(200,200,200, 128))

    def doPlot(self, model=None):
        if model.results is None:
            return
        ax = self.ax
        ax1=self.ax1
        # plot result of odeint solver
        QTPlotting = True  # assumes we are plotting onto a QT GUI form
        if ax == None:
            ax = plt.subplot()
            ax1=ax.twinx()
            QTPlotting = False  # actually, we are just using CLI and showing the plot
        ax.clear()
        ax1.clear()
        t=model.t
        ycar = model.results[:,0]
        ywheel=model.results[:,2]
        accel=model.accel

        if self.chk_LogX.isChecked():
            ax.set_xlim(0.001,model.tmax)
            ax.set_xscale('log')
        else:
            ax.set_xlim(0.0, model.tmax)
            ax.set_xscale('linear')

        if self.chk_LogY.isChecked():
            ax.set_ylim(0.0001,max(ycar.max(), ywheel.max()*1.05))
            ax.set_yscale('log')
        else:
            ax.set_ylim(0.0, max(ycar.max(), ywheel.max()*1.05))
            ax.set_yscale('linear')

        ax.plot(t, ycar, 'b-', label='Body Position')
        ax.plot(t, ywheel, 'r-', label='Wheel Position')
        if self.chk_ShowAccel.isChecked():
            ax1.plot(t, accel, 'g-', label='Body Accel')
            ax1.axhline(y=accel.max(), color='orange')  # horizontal line at accel.max()
            ax1.set_yscale('log' if self.chk_LogAccel.isChecked() else 'linear')

        # add axis labels
        ax.set_ylabel("Vertical Position (m)", fontsize='large' if QTPlotting else 'medium')
        ax.set_xlabel("time (s)", fontsize='large' if QTPlotting else 'medium')
        ax1.set_ylabel("Y'' (g)", fontsize = 'large' if QTPlotting else 'medium')
        ax.legend()

        ax.axvline(x=model.tramp)  # vertical line at tramp
        ax.axhline(y=model.ymag)  # horizontal line at ymag
        # modify the tick marks
        ax.tick_params(axis='both', which='both', direction='in', top=True,
                       labelsize='large' if QTPlotting else 'medium')  # format tick marks
        ax1.tick_params(axis='both', which='both', direction='in', right=True,
                       labelsize='large' if QTPlotting else 'medium')  # format tick marks
        # show the plot
        #$JES CODE FOR PLOT written with the help of Gemini AI
        x1 = model.results[:,0]
        x1dot = model.results[:,1]
        x2 = model.results[:,2]
        x2dot = model.results[:,3]

        y_road = np.array([model.ymag*(ti/model.tramp) if ti<model.tramp else model.ymag for ti in t])

        F_k1 = model.k1*(x1-x2)
        F_c1 = model.c1*(x1dot-x2dot)
        F_k2 = model.k2*(x2-y_road)

        self.ax_force.clear()
        self.ax_force.plot(t, F_k1, 'b-', label='Suspension Spring (k1)')
        self.ax_force.plot(t, F_c1, 'g-', label='Dashpot (c1)')
        self.ax_force.plot(t, F_k2, 'r-', label='Tire Spring (k2)')
        self.ax_force.set_ylabel("Force (N)", fontsize = 'large' if QTPlotting else 'medium')
        self.ax_force.set_xlabel("time (s)", fontsize ='large' if QTPlotting else 'medium')
        self.ax_force.legend()
        if QTPlotting == False: #Showing plot
            plt.show()
        else:
            self.canvas.draw()
            self.canvas_force.draw()

class CarController():
    def __init__(self, args):
        """
        This is the controller I am using for the quarter car model.
        """
        self.input_widgets, self.display_widgets = args
        #unpack widgets with same names as they have on the GUI
        self.le_m1, self.le_v, self.le_k1, self.le_c1, self.le_m2, self.le_k2, self.le_ang, \
         self.le_tmax, self.chk_IncludeAccel = self.input_widgets

        self.gv_Schematic, self.chk_LogX, self.chk_LogY, self.chk_LogAccel, \
        self.chk_ShowAccel, self.lbl_MaxMinInfo, self.layout_horizontal_main = self.display_widgets

        self.model = CarModel()
        self.view = CarView(args)

        #self.chk_IncludeAccel=qtw.QCheckBox()

    def ode_system(self, X, t):
        # define the forcing function equation for the linear ramp
        # It takes self.tramp time to climb the ramp, so y position is
        # a linear function of time.
        if t < self.model.tramp:
            y = self.model.ymag * (t / self.model.tramp)
        else:
            y = self.model.ymag

        x1 = X[0]   #$JES MISSING CODE#  # car position in vertical direction
        x1dot = X[1]    #$JES MISSING CODE#  # car velocity  in vertical direction
        x2 = X[2]   #$JES MISSING CODE#  # wheel position in vertical direction
        x2dot = X[3]    #$JES MISSING CODE#  # wheel velocity in vertical direction

        # write the non-trivial equations in vertical direction
        x1ddot = (-self.model.k1*(x1-x2)-self.model.c1*(x1dot-x2dot))/self.model.m1
        x2ddot = (self.model.k1*(x1-x2)+self.model.c1*(x1dot-x2dot)-self.model.k2*(x2-y))/self.model.m2

        # return the derivatives of the input state vector
        return [x1dot, x1ddot, x2dot, x2ddot]

    def calculate(self, doCalc=True):
        """
        I will first set the basic properties of the car model and then calculate the result
        in another function doCalc.
        """
        #Step 1.  Read from the widgets
        self.model.m1 = float(self.le_m1.text())    #$JES MISSING CODE#
        self.model.m2 = float(self.le_m2.text())    #$JES MISSING CODE#
        self.model.c1 = float(self.le_c1.text())    #$JES MISSING CODE#
        self.model.k1 = float(self.le_k1.text())    #$JES MISSING CODE#
        self.model.k2 = float(self.le_k2.text())    #$JES MISSING CODE#
        self.model.v = float(self.le_v.text())      #$JES MISSING CODE#

        #recalculate min and max k values
        #1 [in] = 0.0254 [m]
        #gravity = 9.81 [m/s^2]
        self.mink1= (self.model.m1*9.81)/(6*.0254)
        self.maxk1=(self.model.m1*9.81)/(3*.0254)
        self.mink2= ((self.model.m1+self.model.m2)*9.81)/(1.5*.0254)
        self.maxk2= ((self.model.m1+self.model.m2)*9.81)/(.75*.0254)
        #Updating limits
        self.model.mink1, self.model.maxk1 = self.mink1, self.maxk1
        self.model.mink2, self.model.maxk2 = self.mink2, self.maxk2

        ymag=6.0/(12.0*3.3)   #This is the height of the ramp in m
        if ymag is not None:
            self.model.ymag = ymag
        self.model.yangdeg = float(self.le_ang.text())
        self.model.tmax = float(self.le_tmax.text())
        if(doCalc):
            self.doCalc()
        self.SSE((self.model.k1, self.model.c1, self.model.k2), optimizing=False)
        self.view.updateView(self.model)

    def setWidgets(self, w):
        self.view.setWidgets(w)
        self.chk_IncludeAccel=self.view.chk_IncludeAccel

    def doCalc(self, doPlot=True, doAccel=True):
        """
        This solves the differential equations for the quarter car model.
        :param doPlot:
        :param doAccel:
        :return:
        """
        v = 1000 * self.model.v / 3600  # convert speed to m/s from kph
        self.model.angrad = self.model.yangdeg * math.pi / 180.0  # convert angle to radians
        self.model.tramp = self.model.ymag / (math.sin(self.model.angrad) * v)  # calculate time to traverse ramp

        self.model.t=np.linspace(0,self.model.tmax,2000)
        ic = [0, 0, 0, 0]
        # run odeint solver
        self.model.results = odeint(self.ode_system, ic, self.model.t)
        if doAccel:
            self.calcAccel()
        if doPlot:
            self.doPlot()

    def calcAccel(self):
        """
        Calculate the acceleration in the vertical direction using the forward difference formula.
        """
        N=len(self.model.t)
        self.model.accel=np.zeros(shape=N)
        vel=self.model.results[:,1]
        for i in range(N):
            if i==N-1:
                h = self.model.t[i] - self.model.t[i-1]
                self.model.accel[i]=(vel[i]-vel[i-1])/(9.81*h)  # backward difference of velocity
            else:
                h = self.model.t[i + 1] - self.model.t[i]
                self.model.accel[i] = (vel[i + 1] - vel[i]) / (9.81 * h)  # forward difference of velocity
            # else:
            #     self.model.accel[i]=(vel[i+1]-vel[i-1])/(9.81*2.0*h)  # central difference of velocity
        self.model.accelMax=self.model.accel.max()
        return True

    def OptimizeSuspension(self):
        """
        Step 1:  set parameters based on GUI inputs by calling self.set(doCalc=False)
        Step 2:  make an initial guess for k1, c1, k2
        Step 3:  optimize the suspension
        :return:
        """
        #Step 1:
        #$JES MISSING CODE HERE$
        self.calculate(doCalc=False)
        #Step 2:
        #JES MISSING CODE HERE$
        #Written with the help of Gemini AI
        x0= np.array([self.model.k1, self.model.c1, self.model.k2])# create a numpy array with initial values for k1, c1, and k2
        #Step 3:
        #JES MISSING CODE HERE$
        answer= minimize(self.SSE, x0, method='Nelder-Mead')    #use the Nelder-Mead method to minimize the SSE function (our objective function)
        self.model.k1, self.model.c1, self.model.k2 = answer.x
        self.view.updateView(self.model)

    def SSE(self, vals, optimizing=True):
        """
        Calculates the sum of square errors between the contour of the road and the car body.
        :param vals:
        :param optimizing:
        :return:
        """
        k1, c1, k2=vals  #unpack the new values for k1, c1, k2
        self.model.k1=k1
        self.model.c1=c1
        self.model.k2=k2
        self.doCalc(doPlot=False)  #solve the odesystem with the new values of k1, c1, k2
        SSE=0
        for i in range(len(self.model.results[:,0])):
            t=self.model.t[i]
            y=self.model.results[:,0][i]
            if t < self.model.tramp:
                ytarget = self.model.ymag * (t / self.model.tramp)
            else:
                ytarget = self.model.ymag
            SSE+=(y-ytarget)**2

        #some penalty functions if the constants are too small
        if optimizing:
            if k1<self.model.mink1 or k1>self.model.maxk1:
                SSE+=100
            if c1<10:
                SSE+=100
            if k2<self.model.mink2 or k2>self.model.maxk2:
                SSE+=100

            # I'm overlaying a gradient in the acceleration limit that scales with distance from a target squared.
            if self.model.accelMax>self.model.accelLim and self.chk_IncludeAccel.isChecked():
                # need to soften suspension
                SSE+=(self.model.accelMax-self.model.accelLim)**2
        self.model.SSE=SSE
        return SSE

    def doPlot(self):
        self.view.doPlot(self.model)
#endregion
#endregion

def main():
    #QCM = CarController()
    #QCM.doCalc()
    app = qtw.QApplication(sys.argv) #Had an error with output crashing, Gemini AI told me to try this to help.
    print("Please run Car_app to see the GUI")
if __name__ == '__main__':
    main()
