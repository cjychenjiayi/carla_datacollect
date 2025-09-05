import carla
import math
import random
import time
import queue
import numpy as np
import cv2
from camera_utils import *

def set_sync(world):
    settings = world.get_settings()
    settings.synchronous_mode = True  # Enables synchronous mode
    settings.fixed_delta_seconds = 0.05
    world.apply_settings(settings)

def gene_cam(world, vehicle, bp_lib, camera_type, offset):
    camera_bp = bp_lib.find(camera_type)
    camera_bp.set_attribute("image_size_x", "1080")
    camera_bp.set_attribute("image_size_y", "720")
    camera_bp.set_attribute("fov", "90")
    camera_init_trans = carla.Transform(carla.Location(z=offset))
    camera = world.spawn_actor(camera_bp, camera_init_trans, attach_to=vehicle)
    image_w = camera_bp.get_attribute("image_size_x").as_int()
    image_h = camera_bp.get_attribute("image_size_y").as_int()
    fov = camera_bp.get_attribute("fov").as_float()
    K = build_projection_matrix(image_w, image_h, fov)
    return camera, K

client = carla.Client('localhost', 2000)
world = client.get_world()



bp_lib = world.get_blueprint_library()
spawn_points = world.get_map().get_spawn_points()

# Spawn the vehicle
vehicle_bp = bp_lib.find('vehicle.lincoln.mkz_2020')
vehicle = world.spawn_actor(vehicle_bp, random.choice(spawn_points))
vehicle.set_autopilot(True)
set_sync(world)
# Generate two cameras
camera_sem_seg, K_sem_seg = gene_cam(world, vehicle, bp_lib, 'sensor.camera.semantic_segmentation', offset=2)
camera_rgb, K_rgb = gene_cam(world, vehicle, bp_lib, 'sensor.camera.rgb', offset=2.05)

# Setup image queues
image_queue_sem_seg = queue.Queue()
image_queue_rgb = queue.Queue()

def process_image_sem_seg(image):
    image.convert(carla.ColorConverter.CityScapesPalette)
    image_queue_sem_seg.put(image)

def process_image_rgb(image):
    image_queue_rgb.put(image)

camera_sem_seg.listen(process_image_sem_seg)
camera_rgb.listen(process_image_rgb)
world.tick()
try:
    while True:
        

        if not image_queue_sem_seg.empty() and not image_queue_rgb.empty():
            # Get images
            image_sem_seg = image_queue_sem_seg.get()
            image_rgb = image_queue_rgb.get()

            # Process semantic segmentation image
            img_sem_seg = np.reshape(np.copy(image_sem_seg.raw_data), (image_sem_seg.height, image_sem_seg.width, 4))

            # Process RGB image
            img_rgb = np.reshape(np.copy(image_rgb.raw_data), (image_rgb.height, image_rgb.width, 4))

            # Display images
            cv2.imshow('Semantic Segmentation Camera', img_sem_seg)
            cv2.imshow('RGB Camera', img_rgb)

            if cv2.waitKey(1) == ord('q'):
                break
            world.tick()
finally:
    # Cleanup
    camera_sem_seg.stop()
    camera_rgb.stop()
    camera_sem_seg.destroy()
    camera_rgb.destroy()
    vehicle.destroy()
    cv2.destroyAllWindows()

