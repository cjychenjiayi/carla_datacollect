import carla
import random
import queue
import numpy as np
import cv2
from camera_utils import *
from carla_utils import *
import random
from datetime import datetime

def main():
    def generate_timestamp_string():
        return datetime.now().strftime("%m_%d_%H_%M")

    timestamp_string = generate_timestamp_string()
    client = carla.Client('localhost', 2000)
    world = client.get_world()
    world = client.load_world("Town10HD_Opt")
    # world.unload_map_layer(carla.MapLayer.ParkedVehicles)
    # world.unload_map_layer(carla.MapLayer.Props)
    random_set_weather(world, special_weather_ratio=0.3)

    bp_lib = world.get_blueprint_library()
    spawn_points = world.get_map().get_spawn_points()

    vehicle_bp = bp_lib.find('vehicle.lincoln.mkz_2020')
    # spawn_point = carla.Transform( carla.Location(x=-40, y=108, z=4),  
    #                               carla.Rotation(pitch=0, yaw=180, roll=0))
    # vehicle = world.spawn_actor(vehicle_bp, spawn_point)

    vehicle = world.spawn_actor(vehicle_bp, random.choice(spawn_points))
    vehicle.set_autopilot(True)
    set_sync(world)
    # spawn_point = carla.Transform( carla.Location(x=-46, y=108, z=0.5),  
    #                               carla.Rotation(pitch=0, yaw=0, roll=0))
    # static_obj = world.spawn_actor(bp_lib.find("static.prop.streetbarrier"), spawn_point)
    # print(static_obj)
    image_queue_sem_seg = queue.Queue()
    image_queue_rgb = queue.Queue()

    def process_image_sem_seg(image):
        image.convert(carla.ColorConverter.CityScapesPalette)
        image_queue_sem_seg.put(image)
    def process_image_rgb(image):
        image_queue_rgb.put(image)
        
    camera_sem_seg, K_sem_seg = gene_cam(world, vehicle, bp_lib, 'sensor.camera.semantic_segmentation', offset=2)
    camera_rgb, K_rgb = gene_cam(world, vehicle, bp_lib, 'sensor.camera.rgb', offset=2.05)
    camera_sem_seg.listen(process_image_sem_seg)
    camera_rgb.listen(process_image_rgb)

    all_npc = []
    bp_lib_vehicle = get_save_bp(world)
    for i in range(10):
        vehicle_bp = random.choice(bp_lib_vehicle)
        try:
            npc = world.spawn_actor(vehicle_bp, random.choice(spawn_points))
            npc.set_autopilot(True)
            all_npc.append(npc)
        except Exception as e:
            print(e)

    static_objects = spawn_random_static_objects(world, num=20)
    all_npc.extend(static_objects)
    # all_npc = [static_obj]
    world.tick()
    try:
        while True:

            if not image_queue_sem_seg.empty() and not image_queue_rgb.empty():
                image_sem_seg = image_queue_sem_seg.get()
                image_rgb = image_queue_rgb.get()
                img_sem_seg = np.reshape(np.copy(image_sem_seg.raw_data), (image_sem_seg.height, image_sem_seg.width, 4))
                cv2.imshow('Semantic Segmentation Camera', img_sem_seg)
                
                img_rgb = np.reshape(np.copy(image_rgb.raw_data), (image_rgb.height, image_rgb.width, 4))
                world_2_camera = np.array(camera_rgb.get_transform().get_inverse_matrix())
                vehicle_loc = vehicle.get_transform().location
                forward_vec = vehicle.get_transform().get_forward_vector()
                
                for npc in all_npc:

                    bb = npc.bounding_box
                    if "static" in str(npc.type_id):
                        bb = get_bbox_bp(str(npc.type_id))
                    npc_transform = npc.get_transform()
                    dist = npc_transform.location.distance(vehicle_loc)
                    
                    if dist < 70:
                        ray = npc_transform.location - vehicle_loc
                        if forward_vec.dot(ray) > 0:
                            vertices = bb.get_local_vertices()
                            verts = [npc_transform.transform(v) for v in vertices]
                            verts = [v for v in bb.get_world_vertices(npc_transform)]
                            x_max, x_min = -image_rgb.width * 2, image_rgb.width * 2
                            y_max, y_min = -image_rgb.height * 2, image_rgb.height * 2
                            
                            for vert in verts:
                                p = get_image_point(vert, K_rgb, world_2_camera)
                                x_max = max(p[0], x_max)
                                x_min = min(p[0], x_min)
                                y_max = max(p[1], y_max)
                                y_min = min(p[1], y_min)
                            if abs(x_max) > image_rgb.width * 1.2 or abs(x_min) > image_rgb.width * 1.2 or abs(y_max) > image_rgb.height * 1.2 or abs(y_min) > image_rgb.height * 1.2:
                                continue
                            
                            cv2.line(img_rgb, (int(x_min),int(y_min)), (int(x_max),int(y_min)), (0,0,255, 255), 2)
                            cv2.line(img_rgb, (int(x_min),int(y_max)), (int(x_max),int(y_max)), (0,0,255, 255), 2)
                            cv2.line(img_rgb, (int(x_min),int(y_min)), (int(x_min),int(y_max)), (0,0,255, 255), 2)
                            cv2.line(img_rgb, (int(x_max),int(y_min)), (int(x_max),int(y_max)), (0,0,255, 255), 2)
                
                cv2.imshow('RGB Camera', img_rgb)
                if cv2.waitKey(1) == ord('q'):
                    break
                world.tick()
                
    except Exception as e:
        print(e)
        pass
    finally:
        for npc in all_npc:
            npc.destroy()
        camera_sem_seg.destroy()
        camera_rgb.destroy()
        vehicle.destroy()

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
    