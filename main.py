from cmu_graphics import *
import numpy as np
import math
import random

#importing classes and helper function for later use
from helper import Camera, Triangle, vector_normalize, vector_dot, projection_matrix, get_average_z, scale_into_view, clip, rotation_matrix_x, rotation_matrix_y, rotation_matrix_z, rotate_around_center

def load_obj(filepath):# function opens and read the blender objects' data
    vertices = []
    triangles = []
    file = open(filepath, 'r') 
    lines = file.readlines()   
    file.close()  

    for line in lines:
        if line.startswith('v '):
            parts = line.strip().split()
            vertex = list(map(float, parts[1:4]))
            vertices.append(vertex)
        elif line.startswith('f '):
            parts = line.strip().split()
            face = []
            for part in parts[1:4]:
                idx = int(part.split('/')[0]) - 1
                face.append(vertices[idx])
            triangles.append(Triangle(*face))
    return triangles

# The function to get the bottom(lowest) coordinates
def getBottomPoints(cube, offset):
    bottomPoints = {}
    for tri in cube:
        for p in tri.p:
            worldP = p + offset
            xz = (rounded(worldP[0]), rounded(worldP[2]))
            if xz not in bottomPoints or worldP[1] > bottomPoints[xz][1]:
                bottomPoints[xz] = worldP
    return list(bottomPoints.values())

# The function to check whether tetromino fell to the ground(board's ground)
def isGroundCollision(app, offset, cube):
    for p in getBottomPoints(cube, offset):
        y = p[1]
        if y >= app.boardHeight or tuple(np.round(p, 1)) in app.fallenCenters:
            return True
    return False

# The function checks whether the point is already taken on the board(it also checks if the piece is within the board too)
def isOverride(app, offset, cube):
    for tri in cube:
        for p in tri.p:
            newP = p + offset
            x, y, z = newP
            if not (-5 <= rounded(x) < app.boardWidth):
                return True
            if not (0 <= rounded(z) < app.boardWidth):
                return True
            if y >= app.boardHeight:
                return True
            if tuple(np.round(newP, 1)) in app.fallenCenters:
                return True
    return False

# The function that checks if the  layer is full and cleans it 
def clearFullLayers(app):
    layersToClear = []
    for y in range(int(app.boardHeight)+1):
        full = True
        for x in range(int(app.boardWidth)):
            for z in range(int(app.boardWidth)):
                if (x, y, z) not in app.fallenCenters:
                    full = False
                    break
            if not full:
                break
        if full:
            layersToClear.append(y)
            app.pointCounter += 1

    if not layersToClear:
        return

    newFallen = []
    for tri, color in app.fallenCubes:
        if all(int(round(p[1])) in layersToClear for p in tri.p):
            continue
        shift = sum(1 for y in layersToClear if any(p[1] > y for p in tri.p))
        shiftedTri = Triangle(*(p - np.array([0, shift, 0]) for p in tri.p))
        newFallen.append((shiftedTri, color))

    app.fallenCubes = newFallen
    app.fallenCenters = set()
    for tri, _ in app.fallenCubes:
        for p in tri.p:
            app.fallenCenters.add(tuple(p.round(1)))

def fallingPiece(app):
    if app.hasFallenCube:
        for tri in app.cube:
            p1 = tri.p[0] + app.offset
            p2 = tri.p[1] + app.offset
            p3 = tri.p[2] + app.offset
            triOffset = Triangle(p1, p2, p3)

            app.fallenCubes.append((triOffset, app.cubeColor))
            for p in triOffset.p:
                app.fallenCenters.add(tuple(p.round(1)))
                if p[1] + app.offset[1] <= 0.5:  
                    app.isGameOver = True
                    return
        clearFullLayers(app)

    app.randomInd = random.randint(0, 6)
    app.cube = load_obj(app.filepaths[app.randomInd])
    for tri in app.cube:
        for i in range(3):
            tri.p[i] = tri.p[i] * 2 + np.array([4, 0, 4])
    app.offset = np.array([0.0, 0.0, 0.0])
    app.hasFallenCube = True
    app.cubeColor = app.colors[app.randomInd]
    

def onAppStart(app):
    # Game setup
    app.showStartScreen = True
    app.gameStart = False
    app.showInstructions = False
    app.isGameOver = False
    app.paused = False
    app.pointCounter = 0

    app.isGameOver = False
    app.paused = False 
    app.restart = False 

    app.pointCounter = 0 

    app.boardWidth =  app.width * 0.08 * 0.4
    app.boardHeight = app.height * 0.08 * 0.8
    app.boardDepth = 15

    app.stepsPerSecond = 30
    app.filepaths = ["R.obj", "Z.obj", "S.obj", "L.obj", "J.obj","T.obj", "C.obj"]
    app.colors = [
        (188, 143, 143),
        (255, 182, 193),
        (221, 160, 221),
        (30, 144, 255),
        (46, 139, 87),
        (240, 230, 140),
        (255, 160, 122)]
    app.fallenCubes = []
    app.fallenCenters = set()
    app.hasFallenCube = False
    
    app.proj = projection_matrix(fov=90, aspect=app.width/app.height, znear=0.1, zfar=1000)
    app.offset = np.array([-5.0, 0.0, 0.0])
    app.camera = Camera()
    app.background = 'aliceBlue'

    fallingPiece(app)

def onStep(app):
    if app.gameStart:
        if not app.isGameOver and not app.paused:
            newOffset = app.offset + np.array([0, 0.5, 0])
            if not isGroundCollision(app, newOffset, app.cube):
                app.offset = newOffset
            else:
                fallingPiece(app)

def onMousePress(app, x, y):
    if app.showStartScreen:
        if app.width/2 - 80 <= x <= app.width/2 + 80:
            if app.height/2 - 25 <= y <= app.height/2 + 25:
                app.showStartScreen = False  # To start the game
                app.gameStart = True
            elif app.height/2 + 60 <= y <= app.height/2 + 110:
                app.showStartScreen = False
                app.showInstructions = True  # To show the game instructions

def onKeyPress(app, key):
    if key == 'r': # to restart and go back
        onAppStart(app)
    if key == 'p':# to pause 
        app.paused = not app.paused 

    if not app.isGameOver or not app.paused:
        if key == 'left': app.camera.yaw -= 0.1
        elif key == 'right': app.camera.yaw += 0.1
        elif key == 'up': app.camera.pitch += 0.1
        elif key == 'down': app.camera.pitch -= 0.1

        d = 0.5
        trialOffset = np.copy(app.offset)
        if key == 'a': trialOffset[0] -= d
        elif key == 'd': trialOffset[0] += d
        elif key == 's': trialOffset[2] += d
        elif key == 'w': trialOffset[2] -= d

        if not isOverride(app, trialOffset, app.cube):
            app.offset = trialOffset

        if key == '+':
            app.camera.radius -= 1
        elif key == '-':
            app.camera.radius += 1

        if key in ['z', 'x', 'y']:
            axis = key
            newCube = []
            center = np.mean([p for tri in app.cube for p in tri.p], axis=0)
            for tri in app.cube:
                newP = [rotate_around_center(p, center, axis) for p in tri.p]
                newCube.append(Triangle(*newP))
            if not isOverride(app, app.offset, newCube):
                app.cube = newCube
        app.camera.update_position()
    
def draw_transformed(tri, color, mat_view, app):
    triDraw = []  # the list to store visible triangles for later sorting and drawing

    tri_view = tri.apply_matrix(mat_view)  # to transform triangle from world to camera space

    # To calculate the triangle's normal vector
    v1 = tri_view.p[1] - tri_view.p[0]
    v2 = tri_view.p[2] - tri_view.p[0]
    normal = vector_normalize(np.cross(v1, v2))

    # To check if triangle is facing the camera
    dp_view = vector_dot(normal, tri_view.p[0])
    
    if dp_view < 0:  # to draw only draw triangles that face the camera
        tri_clip = clip(tri_view, nearZ=0.2)  # clipping triangle near the camera
        for tri in tri_clip:
            # Compute average depth for sorting
            avg_z = sum(p[2] for p in tri.p) / 3
            triDraw.append((avg_z, tri, normal))  # Store with normal for lighting

        # To draw from farthest to nearest
        triDraw.sort(reverse=True, key=get_average_z)
        for i, tri, normal in triDraw:
            light_dir = np.array([0, 0, -1])  # gives the light direction from the front
            dp_light = max(0.3, min(vector_dot(normal, light_dir), 0.8))  # determines the lighting strength

            # Apply lighting to color
            r = int(color[0] * dp_light)
            g = int(color[1] * dp_light)
            b = int(color[2] * dp_light)
            lit_color = rgb(r, g, b)  # gives the final color with lighting applied

            # Project triangle to 2D screen space
            projected = tri.apply_matrix(app.proj)
            pts = [scale_into_view(p, app.width//2, app.height//2) for p in projected.p]
            p0, p1, p2 = pts

            # To draw the triangle on screen
            drawPolygon(float(p0[0]), float(p0[1]),
                        float(p1[0]), float(p1[1]),
                        float(p2[0]), float(p2[1]),
                        fill=lit_color)

def redrawAll(app):
    if app.showStartScreen:
        drawLabel('3D TETRIS', app.width/2, app.height/4,
                  size=50, bold=True, font='monospace')
        
        # Start Button
        drawRect(app.width/2 - 80, app.height/2 - 25, 160, 50,
                 fill='lightGreen', border='black')
        drawLabel('Start Game', app.width/2, app.height/2,
                  size=20, bold=True, font='monospace')
        
        # Instructions Button
        drawRect(app.width/2 - 80, app.height/2 + 60, 160, 50,
                 fill='lightBlue', border='black')
        drawLabel('Instructions', app.width/2, app.height/2 + 85,
                  size=20, bold=True, font='monospace')
        

    if app.showInstructions:
        leftX = app.width * 0.5
        lineHeight = app.height * 0.05
        drawLabel('Instructions', leftX, lineHeight,
                  size=30, bold=True, font='monospace')
        # Movement Instructions
        drawLabel('Tetromino Controls:', leftX, lineHeight * 2.5,
                size=18, bold=True, font='monospace')
        drawLabel('W: move backward', leftX, lineHeight * 3.5,
                size=16, font='monospace')
        drawLabel('S: move forward', leftX, lineHeight * 4.5,
                size=16, font='monospace')
        drawLabel('A: move left', leftX, lineHeight * 5.5,
                size=16, font='monospace')
        drawLabel('D: move right', leftX, lineHeight * 6.5,
                size=16, font='monospace')

        # Rotation Instructions
        drawLabel('Z: rotate around Z axis', leftX, lineHeight * 7.5,
                size=16, font='monospace')
        drawLabel('Y: rotate around Y axis', leftX, lineHeight * 8.5,
                size=16, font='monospace')
        drawLabel('X: rotate around X axis', leftX, lineHeight * 9.5,
                size=16, font='monospace')

        # Camera Instructions
        drawLabel('Camera Controls:', leftX, lineHeight * 11,
                size=18, bold=True, font='monospace')
        drawLabel('←: yaw left', leftX, lineHeight * 12,
                size=16, font='monospace')
        drawLabel('→: yaw right', leftX, lineHeight * 13,
                size=16, font='monospace')
        drawLabel('↑: pitch upward', leftX, lineHeight * 14,
                size=16, font='monospace')
        drawLabel('↓: pitch downward', leftX, lineHeight * 15,
                size=16, font='monospace')
        drawLabel('Press R to GO BACK or Restart the game', leftX, lineHeight * 16,
                size=16, font='monospace')
        drawLabel('Press P to Pause the game', leftX, lineHeight * 17,
                size=16, font='monospace')
        
    if app.gameStart :
        mat_view = app.camera.get_view_matrix() # we get the view matrix (from camera's position)
        for tri, color in app.fallenCubes:# to draw already fallen cubes
            draw_transformed(tri, color, mat_view, app)
        for tri in app.cube: # to draw new falling pieces 
            triOffset = Triangle(*(p + app.offset for p in tri.p))
            draw_transformed(triOffset, app.cubeColor, mat_view, app)
        if app.isGameOver: # once the top border is achieved, game is over and the message will be shown
            drawLabel("GAME OVER", app.width//2, app.height//2,
                  size=50, bold=True, font = 'monospace', border = 'red')
        drawLabel(f'Points: {app.pointCounter}', app.width * 0.2, app.height * 0.1, size=20, bold=True, font='monospace', border='black')

 
runApp()
