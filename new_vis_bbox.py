import carla
import math
import random
import time
import queue
import numpy as np
import cv2

def build_projection_matrix(w, h, fov, is_behind_camera=False):
    focal = w / (2.0 * np.tan(fov * np.pi / 360.0))
    K = np.identity(3)
    if is_behind_camera:
        K[0, 0] = K[1, 1] = -focal
    else:
        K[0, 0] = K[1, 1] = focal
    K[0, 2] = w / 2.0
    K[1, 2] = h / 2.0
    return K

def get_image_point(loc, K, w2c):
    point = np.array([loc.x, loc.y, loc.z, 1])
    point_camera = np.dot(w2c, point)
    point_camera = [point_camera[1], -point_camera[2], point_camera[0]]
    point_img = np.dot(K, point_camera)
    point_img[0] /= point_img[2]
    point_img[1] /= point_img[2]
    return point_img[0:2]

def point_in_canvas(pos, img_h, img_w):
    return pos[0] >= 0 and pos[0] < img_w and pos[1] >= 0 and pos[1] < img_h

def set_sync(world):
    settings = world.get_settings()
    settings.synchronous_mode = True # Enables synchronous mode
    settings.fixed_delta_seconds = 0.05
    world.apply_settings(settings)

def gene_cam(world, vehicle, bp_lib):
    camera_bp = bp_lib.find('sensor.camera.rgb')
    camera_init_trans = carla.Transform(carla.Location(z=2))
    camera = world.spawn_actor(camera_bp, camera_init_trans, attach_to=vehicle)
    image_w = camera_bp.get_attribute("image_size_x").as_int()
    image_h = camera_bp.get_attribute("image_size_y").as_int()
    fov = camera_bp.get_attribute("fov").as_float()
    K = build_projection_matrix(image_w, image_h, fov)
    K_b = build_projection_matrix(image_w, image_h, fov, is_behind_camera=True)
    return camera, K, K_b



client = carla.Client('localhost', 2000)
world  = client.get_world()
world.unload_map_layer(carla.MapLayer.ParkedVehicles)
world.unload_map_layer(carla.MapLayer.Props)

bp_lib = world.get_blueprint_library()
spawn_points = world.get_map().get_spawn_points()

vehicle_bp = bp_lib.find('vehicle.lincoln.mkz_2020')
vehicle = world.spawn_actor(vehicle_bp, random.choice(spawn_points))
vehicle.set_autopilot(True)

camera, K, K_b = gene_cam(world, vehicle, bp_lib)
set_sync(world)
image_queue = queue.Queue()
camera.listen(image_queue.put)
all_npc = []
for i in range(10):
    vehicle_bp = random.choice(bp_lib.filter('vehicle'))
    try:
        npc = world.spawn_actor(vehicle_bp, random.choice(spawn_points))
        npc.set_autopilot(True)
        all_npc.append(npc)
    except:
        pass


world.tick()
image = image_queue.get()
img = np.reshape(np.copy(image.raw_data), (image.height, image.width, 4)) 

cv2.namedWindow('ImageWindowName', cv2.WINDOW_AUTOSIZE)
cv2.imshow('ImageWindowName',img)
cv2.waitKey(1)


edges = [[0,1], [1,3], [3,2], [2,0], [0,4], [4,5], [5,1], [5,7], [7,6], [6,4], [6,2], [7,3]]
try:
    while True:
        image = image_queue.get()
        img = np.reshape(np.copy(image.raw_data), (image.height, image.width, 4))
        world_2_camera = np.array(camera.get_transform().get_inverse_matrix())
        for npc in world.get_actors().filter('*vehicle*'):
            if npc.id != vehicle.id:
                bb = npc.bounding_box
                dist = npc.get_transform().location.distance(vehicle.get_transform().location)
                if dist < 50:
                    forward_vec = vehicle.get_transform().get_forward_vector()
                    ray = npc.get_transform().location - vehicle.get_transform().location

                    if forward_vec.dot(ray) > 0:
                        verts = [v for v in bb.get_world_vertices(npc.get_transform())]
                        x_max = -image.width * 2
                        x_min = image.width * 2
                        y_max = -image.height * 2
                        y_min = image.height * 2

                        for vert in verts:
                            p = get_image_point(vert, K, world_2_camera)
                            if p[0] > x_max:
                                x_max = p[0]
                            if p[0] < x_min:
                                x_min = p[0]
                            if p[1] > y_max:
                                y_max = p[1]
                            if p[1] < y_min:
                                y_min = p[1]
                        if abs(x_max) > image.width * 1.2 or abs(x_min) > image.width * 1.2 or abs(y_max) > image.height * 1.2 or abs(y_min) > image.height * 1.2:
                            continue
                        
                        cv2.line(img, (int(x_min),int(y_min)), (int(x_max),int(y_min)), (0,0,255, 255), 2)
                        cv2.line(img, (int(x_min),int(y_max)), (int(x_max),int(y_max)), (0,0,255, 255), 2)
                        cv2.line(img, (int(x_min),int(y_min)), (int(x_min),int(y_max)), (0,0,255, 255), 2)
                        cv2.line(img, (int(x_max),int(y_min)), (int(x_max),int(y_max)), (0,0,255, 255), 2)
                        # verts = [v for v in bb.get_world_vertices(npc.get_transform())]
                        # for edge in edges:
                        #     p1 = get_image_point(verts[edge[0]], K, world_2_camera)
                        #     p2 = get_image_point(verts[edge[1]],  K, world_2_camera)

                        #     p1_in_canvas = point_in_canvas(p1, image_h, image_w)
                        #     p2_in_canvas = point_in_canvas(p2, image_h, image_w)

                        #     if not p1_in_canvas and not p2_in_canvas:
                        #         continue

                        #     ray0 = verts[edge[0]] - camera.get_transform().location
                        #     ray1 = verts[edge[1]] - camera.get_transform().location
                        #     cam_forward_vec = camera.get_transform().get_forward_vector()

                        #     # One of the vertex is behind the camera
                        #     if not (cam_forward_vec.dot(ray0) > 0):
                        #         p1 = get_image_point(verts[edge[0]], K_b, world_2_camera)
                        #     if not (cam_forward_vec.dot(ray1) > 0):
                        #         p2 = get_image_point(verts[edge[1]], K_b, world_2_camera)

                        #     cv2.line(img, (int(p1[0]),int(p1[1])), (int(p2[0]),int(p2[1])), (255,0,0, 255), 1)        
        world.tick()
        cv2.imshow('ImageWindowName',img)
        if cv2.waitKey(1) == ord('q'):
            break
except:
    pass
finally:
    for npc in all_npc:
        npc.destroy()
    camera.destroy()
    vehicle.destroy()
cv2.destroyAllWindows()