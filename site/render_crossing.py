"""Render camera frames from the Higgsfield GLB. See README for Blender and atlas commands."""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
WIDTH, HEIGHT, FRAMES, COLUMNS = 832, 444, 49, 7
START, END = 3.25, -15.35
AXLES = [-8.51, -4.55, -3.22, 6.61, 7.94]
SENSOR = -6.48


def render(directory):
    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "truck.glb"))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.view_settings.view_transform = 'AgX'
    world = bpy.data.worlds.new('Soft daylight')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.76, .83, .9, 1)
    world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .9
    # A sun keeps illumination constant along the full run of road.
    light_data = bpy.data.lights.new('Afternoon sunlight', 'SUN')
    light_data.energy = 2.5
    light_data.angle = math.radians(12)
    light = bpy.data.objects.new('Afternoon sunlight', light_data)
    scene.collection.objects.link(light)
    light.rotation_euler = Vector((.35, .55, -1)).to_track_quat('-Z', 'Y').to_euler()
    bpy.data.objects['Road'].scale.x *= 3
    rig = bpy.data.objects['Truck']
    assert bpy.data.objects.get('Sensor') and bpy.data.objects.get('Road')
    start = rig.location.copy()
    cam_data = bpy.data.cameras.new("Crossing camera")
    cam = bpy.data.objects.new("Crossing camera", cam_data)
    scene.collection.objects.link(cam)
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 24
    view = Vector((-15, -31, 15))
    cam.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    directory.mkdir(parents=True, exist_ok=True)
    for index in range(FRAMES):
        fraction = index / (FRAMES - 1)
        offset = START + fraction * (END - START)
        rig.location.x = start.x + offset
        for axle_index in range(1, 6):
            axle = bpy.data.objects.get(f'Axle_{axle_index}')
            if axle:
                axle.rotation_mode = 'XYZ'
                axle.rotation_euler.y = (offset - START) / .565
        cam.location = view + Vector((offset * .92, 0, 1.8))
        scene.render.filepath = str(directory / f'{index:02d}.png')
        bpy.ops.render.render(write_still=True)


def assemble(directory):
    from PIL import Image, ImageFilter
    bg = (28, 35, 37)
    rows = math.ceil(FRAMES / COLUMNS)
    atlas = Image.new("RGB", (WIDTH*COLUMNS, HEIGHT*rows), bg)
    for index in range(FRAMES):
        with Image.open(directory / f'{index:02d}.png') as view:
            frame = Image.new("RGB", view.size, bg)
            frame.paste(view.convert("RGB"), mask=view.getchannel("A"))
            frame = frame.filter(ImageFilter.MedianFilter(3))
            if index == 0:
                frame.save(ASSETS / 'crossing-poster.webp', quality=91, method=6)
            atlas.paste(frame, (index % COLUMNS * WIDTH, index // COLUMNS * HEIGHT))
    atlas.save(ASSETS / 'crossing.webp', quality=81, method=6)
    params = dict(width=WIDTH, height=HEIGHT, frames=FRAMES, columns=COLUMNS,
                  start=START, end=END, axles=AXLES, sensor=SENSOR)
    (ASSETS / 'crossing.json').write_text(json.dumps(params, indent=2) + '\n')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    action, directory = args
    if action == "render":
        render(Path(directory).resolve())
    elif action == "assemble":
        assemble(Path(directory).resolve())
    else:
        raise ValueError("Expected render or assemble")
