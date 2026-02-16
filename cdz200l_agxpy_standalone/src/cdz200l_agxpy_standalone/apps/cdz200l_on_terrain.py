# Copyright VMC Motion Technologies Co., Ltd.
# Licensed under the Apache-2.0 license. See LICENSE.

# AGX Dynamics imports
import agx
import agxOSG
import agxTerrain
from agxPythonModules.utils.environment import init_app, simulation, root, application

# Python imports
import sys
import math
from pathlib import Path
import importlib

from cdz200l_agxpy_standalone import cdz200l_keyboard_gamepad, cdz200l_monitor, cdz200l

importlib.reload(cdz200l)
importlib.reload(cdz200l_monitor)
importlib.reload(cdz200l_keyboard_gamepad)


def set_camera_pose():
    app = application()
    camera_data = app.getCameraData()
    camera_data.nearClippingPlane = 0.1
    camera_data.farClippingPlane = 500
    app.applyCameraData(camera_data)

    eye = agx.Vec3(3.3141901441057615E+00, 2.1729525526125535E+01, 1.2227188518569355E+01)
    center = agx.Vec3(-1.8181399106979370E+00, -8.7373352050781250E-01, 1.7003265619277954E+00)
    up = agx.Vec3(-0.1582, -0.3871, 0.9084)
    app.setCameraHome(eye, center, up)


def add_contact_material_ground_vs_track(mat_ground, mat_track):
    cmat: agx.ContactMaterial = simulation().getMaterialManager().getOrCreateContactMaterial(mat_ground, mat_track)
    cmat.setRestitution(0)
    cmat.setFrictionCoefficient(1, agx.ContactMaterial.PRIMARY_DIRECTION)
    cmat.setSurfaceViscosity(1.0E-6, agx.ContactMaterial.PRIMARY_DIRECTION)
    cmat.setFrictionCoefficient(0.25, agx.ContactMaterial.SECONDARY_DIRECTION)
    cmat.setSurfaceViscosity(6.0E-6, agx.ContactMaterial.SECONDARY_DIRECTION)
    return cmat


def add_contact_material_wheel_vs_track(mat_wheel, mat_track):
    cmat: agx.ContactMaterial = simulation().getMaterialManager().getOrCreateContactMaterial(mat_wheel, mat_track)
    cmat.setYoungsModulus(1e10)
    cmat.setRestitution(0)
    cmat.setSurfaceViscosity(1)
    return cmat


def add_terrain(material: agx.Material):
    resolution_x = 200
    resolution_y = 200
    element_size = 0.15
    maximum_depth = 2
    terrain = agxTerrain.Terrain(resolution_x, resolution_y, element_size, maximum_depth)
    terrain.loadLibraryMaterial("dirt_1")
    terrain.setMaterial(material, agxTerrain.Terrain.MaterialType_TERRAIN)
    ecp: agxTerrain.ExcavationContactProperties = terrain.getTerrainMaterial().getExcavationContactProperties()
    ecp.setAggregateStiffnessMultiplier(0.1)
    terrain.getProperties().setDeleteSoilParticlesOutsideBounds(True)

    simulation().add(terrain)

    renderer = agxOSG.TerrainVoxelRenderer(terrain, root())
    renderer.setRenderHeightField(True)
    renderer.setRenderSoilParticlesMesh(True)
    renderer.setRenderCompaction(True, agx.RangeReal(0.85, 1.15))
    simulation().add(renderer)

    return terrain


def create_pile(**kwargs):
    """
    Creates a pile of soil in the terrain
    """
    length = kwargs.get("length", 4)
    width = kwargs.get("width", 2)
    height = kwargs.get("height", 2)
    direction = kwargs.get("direction", agx.Vec3(1, 0, 0))
    location = kwargs.get("location", agx.Vec3(0, 0, 0))
    compaction = kwargs.get("compaction", 1.0)
    terrain = kwargs["terrain"]

    numLenPoints = int(length / terrain.getElementSize()) + 1
    numWidthPoints = int(width / terrain.getElementSize()) + 1

    direction.normalize()
    widthDirection = agx.Vec3(0, 0, 1).cross(direction)
    widthDirection.normalize()

    interface = terrain.getTerrainGridControl()

    l_a_inc = math.pi / numLenPoints
    w_a_inc = math.pi / numWidthPoints

    for n in range(0, numLenPoints):
        for w in range(0, numWidthPoints):
            w_inc = int(w - numWidthPoints / 2.0) * terrain.getElementSize()
            l_inc = int(n) * terrain.getElementSize()

            gridPoint = terrain.getClosestGridPoint(
                location + widthDirection * w_inc + direction * l_inc
            )
            h = height * math.sin(l_a_inc * n) * math.cos(w_a_inc * w - math.pi / 2)
            interface.addSolidOccupancyInColumnToHeight(gridPoint, h, compaction)


def buildScene1():
    sim = simulation()
    agx.setNumThreads(0)
    agx.setNumThreads(int(agx.getNumThreads() / 2))

    # Add materials
    mt_ground = agx.Material("MT_Ground")
    mt_wheel = agx.Material("MT_Wheel")
    mt_track = agx.Material("MT_Track")
    sim.add(mt_ground)
    sim.add(mt_wheel)
    sim.add(mt_track)
    cm_ground_vs_track = add_contact_material_ground_vs_track(mt_ground, mt_track)
    cm_wheel_vs_track = add_contact_material_wheel_vs_track(mt_wheel, mt_track)

    # Add terrain
    terrain = add_terrain(mt_ground)
    create_pile(terrain=terrain, length=20, location=agx.Vec3(-7, 0, 0), height=1, width=3)

    # Add bulldozer
    bulldozer = cdz200l.add_bulldozer()
    bulldozer.setPosition(-10, 0, 0)
    cdz200l.setup_terrain_shovel(bulldozer)
    cdz200l.setup_wheel_material(bulldozer, mt_wheel)
    cdz200l.setup_track_material(bulldozer, mt_track, cm_ground_vs_track)

    # Keyboard, Gamepad
    cdz200l_keyboard_gamepad.setup_keyboard_gamepad_speed_control(bulldozer)
    # Monitor
    cdz200l_monitor.setup_bulldozer_monitor(bulldozer)

    set_camera_pose()


# Entry point when this script is used with agxViewer
def buildScene():
    scene_file = application().getArguments().getArgumentName(1)
    application().addScene(scene_file, "buildScene1", ord('1'))

    application().setAutoStepping(True)
    buildScene1()


# Entry point when this script is started with ros2
def main():
    # Colcon injects the console_scripts command name to sys.argv[0], but AGX must read this file path for loading.
    sys.argv[0] = str(Path(__file__).resolve())
    init_app(name="__main__", scenes=[(buildScene, '1')])


# Entry point when this script is started with python executable
if __name__ == "__main__":
    main()
