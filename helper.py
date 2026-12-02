import numpy as np
import math


class Triangle:
    def __init__(self, p1, p2, p3):
        self.p = [np.array(p1), np.array(p2), np.array(p3)]

    def apply_matrix(self, matrix):
        p1 = matrix_multiply_vector(matrix, self.p[0])
        p2 = matrix_multiply_vector(matrix, self.p[1])
        p3 = matrix_multiply_vector(matrix, self.p[2])
        return Triangle(p1, p2, p3)


class Camera:
    def __init__(self):
        self.target = np.array([3.0, 10.0, 3.0])
        self.position = np.array([2.0, -10.0, 2.0]) 

        self.radius = 15.0
        #self.theta = 0.0
        self.yaw = 0.1
        self.pitch = 0.3

        self.up = np.array([0, 1, 0])
        self.update_position()

    def update_position(self):
        x = self.radius * math.cos(self.pitch) * math.sin(self.yaw)
        y = self.radius * math.sin(self.pitch)
        z = self.radius * math.cos(self.pitch) * math.cos(self.yaw)
        self.position = np.array([x, y, z])

    def get_view_matrix(self):
        mat = matrix_point_at(self.position, self.target, self.up)
        return matrix_quick_inverse(mat)
    
def vector_dot(v1, v2): return float(np.dot(v1, v2))
def vector_cross(v1, v2): return np.cross(v1, v2)
def vector_normalize(v): return v / np.linalg.norm(v) if np.linalg.norm(v) != 0 else v

def clip(tri, nearZ=0.2):
    inside, outside = [], []
    for v in tri.p:
        (inside if v[2] >= nearZ else outside).append(v)
    if len(inside) == 0:
        return []
    elif len(inside) == 3:
        return [tri]
    elif len(inside) == 1:
        p0 = inside[0]
        p1 = interpolate(p0, outside[0], nearZ)
        p2 = interpolate(p0, outside[1], nearZ)
        return [Triangle(p0, p1, p2)]
    elif len(inside) == 2:
        p0, p1 = inside
        p2 = interpolate(p0, outside[0], nearZ)
        p3 = interpolate(p1, outside[0], nearZ)
        return [Triangle(p0, p1, p2), Triangle(p1, p3, p2)]
    

def interpolate(p1, p2, nearZ):
    t = (nearZ - p1[2]) / (p2[2] - p1[2])
    return p1 + t * (p2 - p1)

def matrix_multiply_vector(m, v):
    v4 = np.append(v, 1)
    result = m @ v4
    if result[3] != 0:
        result /= result[3]
    return result[:3]



def get_average_z(triangle_data):
    return triangle_data[0]

def scale_into_view(p, width, height):
    x = (p[0] + 8) * 0.2 * width//2
    y = (1 - (p[1] + 2) * 0.2) * height//2
    return x, y

def matrix_point_at(pos, target, up):
    forward = vector_normalize(target - pos)
    a = forward * vector_dot(up, forward)
    new_up = vector_normalize(up - a)
    right = vector_cross(new_up, forward)

    mat = np.identity(4)
    mat[0, :3] = right
    mat[1, :3] = new_up
    mat[2, :3] = forward
    mat[:3, 3] = pos
    return mat

def matrix_quick_inverse(m):
    inv = np.identity(4)
    inv[:3, :3] = m[:3, :3].T
    inv[:3, 3] = -m[:3, :3].T @ m[:3, 3]
    return inv



def projection_matrix(fov, aspect, znear, zfar):
    f = 1 / math.tan(math.radians(fov) / 2)
    m = np.zeros((4, 4))
    m[0][0] = f / aspect
    m[1][1] = f
    m[2][2] = zfar / (zfar - znear)
    m[3][2] = (-zfar * znear) / (zfar - znear)
    m[2][3] = 1
    m[3][3] = 0
    return m


def rotation_matrix_y(theta):
    return np.array([
        [ math.cos(theta), 0, math.sin(theta)],
        [ 0,              1, 0             ],
        [-math.sin(theta), 0, math.cos(theta)]
    ])


def rotation_matrix_z(theta):
    return np.array([
        [math.cos(theta), math.sin(theta), 0],
        [-math.sin(theta), math.cos(theta), 0],
        [0, 0, 1]
    ])

def rotation_matrix_x(theta):
    return np.array([
        [1, 0, 0],
        [0, math.cos(theta), math.sin(theta)],
        [0, -math.sin(theta), math.cos(theta)]
    ])

def rotate_around_center(p, center, axis, theta = math.pi / 2):
    theta = math.pi / 2
    p = p - center
    if axis == 'x': 
        R = rotation_matrix_x(theta)
    elif axis == 'y': 
        R = rotation_matrix_y(theta)
    else: 
        R = rotation_matrix_z(theta)
    return R @ p + center