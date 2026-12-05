"""Render the portfolio's side-profile treatment of the original Higgsfield model.

blender -b -P site/render_profile.py -- /tmp/truck-profile.png
python site/render_profile.py /tmp/truck-profile.png
"""
from pathlib import Path
import sys

ASSETS = Path(__file__).resolve().parent / "assets"


def render(target):
    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "truck.glb"))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    for name in ("Road", "Sensor"):
        for obj in bpy.data.objects[name].children_recursive:
            obj.hide_render = True
    for name, color in {
        "Safety amber": (.69, .009, .014, 1),
        "Ivory enamel": (.57, .008, .013, 1),
        "Painted aluminium rib": (.51, .007, .012, 1),
    }.items():
        mat = bpy.data.materials[name]
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = .12
        bsdf.inputs["Roughness"].default_value = .32
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .45
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.75, .8, .9, 1)
    for location, power, size in [((-5, 8, 12), 4200, 11), ((7, -4, 9), 3600, 9), ((0, 12, 3), 950, 9)]:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy, light.data.shape, light.data.size = power, "DISK", size
        light.rotation_euler = (Vector((0, 0, 1)) - light.location).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.cameras.new("Side elevation")
    cam = bpy.data.objects.new("Side elevation", camera)
    scene.collection.objects.link(cam)
    camera.type = "ORTHO"
    camera.ortho_scale = 21.8
    target_point = Vector((-.1, 0, 2.05))
    view = Vector((-2.6, 39, 2.5))
    cam.location = target_point + view
    cam.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = 1720, 440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    target = Path(sys.argv[-1]).resolve()
    if "--" in sys.argv:
        render(target)
    else:
        from PIL import Image
        with Image.open(target) as image:
            image.save(ASSETS / "truck-profile.webp", quality=92, method=6)
