# Copyright VMC Motion Technologies Co., Ltd.
# Licensed under the Apache-2.0 license. See LICENSE.

# AGX Dynamics imports
import agx
import agxPython
import agxCollide
import agxIO
import agxOSG
import agxSDK
import agxUtil
import osg
import agxVehicle
from agxPythonModules.utils.callbacks import StepEventCallback
from agxPythonModules.utils.environment import init_app, simulation, root, application

# Python imports
import sys
import os
import math
from typing import Optional
from pathlib import Path

base_dir = Path(__file__).resolve().parent
g_agx_file_path = (base_dir / "../../../agx_file/cdz200l.agx").resolve().as_posix()
g_bucket_agx_file_path = (base_dir / "../../../agx_file/cdz200l_bucket.agx").resolve().as_posix()
g_shoe_visual_path = (base_dir / "../../../agx_file/track_shoelink.obj").resolve().as_posix()
g_texture_file = (base_dir / "../../../agx_file/track_shoelink.mtl").resolve().as_posix()


def create_track(track_name, rb_sprocket, rb_idler, rb_rollers):
    track = agxVehicle.Track(46, 0.76, 0.146, 0.0001)
    track.setName(track_name)

    def find_cylinder_shape(rb: agx.RigidBody) -> Optional[agxCollide.Cylinder]:
        for g in rb.getGeometries():
            if not "Collider" in g.getName():
                continue
            for s in g.getShapes():
                if s.getType() == agxCollide.Shape.CYLINDER:
                    return s.asCylinder()
        print("Warning: Collider not found in ", rb.getName())
        return None

    def create_wheel(wheel_type, rb_wheel: agx.RigidBody):
        wheel_shape = find_cylinder_shape(rb_wheel)
        wheel_radius = wheel_shape.getRadius()
        wheel_frame = agx.AffineMatrix4x4()
        # print(wheelGeometry.getPosition())
        wheel_frame.setTranslate(wheel_shape.getTransform().getTranslate())
        local_wheel_frame = wheel_frame * rb_wheel.getTransform().inverse()
        wheel = agxVehicle.TrackWheel(wheel_type, wheel_radius, rb_wheel, local_wheel_frame)
        return wheel

    track.add(create_wheel(agxVehicle.TrackWheel.SPROCKET, rb_sprocket))
    track.add(create_wheel(agxVehicle.TrackWheel.IDLER, rb_idler))
    for roller in rb_rollers:
        wheel = create_wheel(agxVehicle.TrackWheel.ROLLER, roller)
        track.add(wheel)
        if "UpperRoller" in roller.getName():
            wheel.setEnableProperty(agxVehicle.TrackWheel.SPLIT_SEGMENTS, True)
    track.initialize()
    return track


def set_track_shoe_visual(track: agxVehicle.Track):
    shoe_visual_data = agxOSG.readNodeFile(g_shoe_visual_path, False)

    # if True:
    #     # agxOSG.setTexture(shoe_visual_data, g_texture_file, True, agxOSG.DIFFUSE_TEXTURE, 0.4, 1.8)
    #     agxOSG.setTexture(shoe_visual_data, g_texture_file, True, agxOSG.DIFFUSE_TEXTURE, 1, 1)
    # if True:
    #     color = agx.Vec4f(0.10, 0.11, 0.12, 1.0)
    #     agxOSG.setDiffuseColor(shoe_visual_data, color)
    #     agxOSG.setAmbientColor(shoe_visual_data, color * 0.2)
    #     # agxOSG.setSpecularColor(shoe_visual_data, vagx.saturateVec4f(desc.color * 2.0))
    #     agxOSG.setShininess(shoe_visual_data, 128)

    # def find_track_node_size() -> agx.Vec3:
    #     rb = track.nodes()[0].getRigidBody()
    #     geometry = rb.getGeometries()[0]
    #     box = geometry.getShapes()[0].asBox()
    #     return box.getHalfExtents()

    # print(find_track_node_size())

    rotation = agx.AffineMatrix4x4()
    rotation.setRotate(agx.EulerAngles(0, -agx.PI_2, 0))

    pin_interval = 203.2 * 1e-3 / 2
    shoe_visual_transform = agxOSG.Transform()
    shoe_visual_transform.setMatrix(rotation)
    shoe_visual_transform.setTranslate(agx.Vec3(0, 0, pin_interval))
    shoe_visual_transform.addChild(shoe_visual_data)

    # Attach visual node to track nodes
    track_nodes = track.nodes()
    it = track_nodes.begin()
    while it != track_nodes.end():
        track_node: agxVehicle.TrackNode = it.get()
        geometry_node = agxOSG.GeometryNode(track_node.getRigidBody().getGeometries()[0])
        geometry_node.addChild(shoe_visual_transform)
        root().addChild(geometry_node)
        it.inc()


def attach_tracks(bulldozer: agxSDK.Assembly):
    rbs: list[agx.RigidBody] = bulldozer.getRigidBodies()

    def _create_track(track_name, sprocket_name, idler_name, roller_name):
        sprocket = bulldozer.getRigidBody(sprocket_name)
        idler = bulldozer.getRigidBody(idler_name)
        rollers = [rb for rb in rbs if roller_name in rb.getName()]
        _track = create_track(track_name, sprocket, idler, rollers)
        bulldozer.add(_track)
        simulation().add(_track)
        track_visual_node: osg.Node = agxOSG.createVisual(_track, root())
        agxOSG.setAlpha(track_visual_node, 0.3)
        root().removeChild(track_visual_node)
        return _track

    track_l = _create_track("Track_L", "RB_Sprocket_L", "RB_Idler_L", "Roller_L")
    track_r = _create_track("Track_R", "RB_Sprocket_R", "RB_Idler_R", "Roller_R")

    for track in [track_l, track_r]:
        for node in track.nodes():  # type: agxVehicle.TrackNode
            track_rb: agx.RigidBody = node.getRigidBody()
            track_rb.setName("RB_TrackNode")
            track_rb.getMassProperties().setMass(46.0)

        chassis = bulldozer.getRigidBody("RB_MainStructure")
        track_implementation = agxVehicle.ReducedOrderTrackImplementation(chassis)
        track.setTrackImplementation(track_implementation, True)

        # According to the documentation, this alone should enable the reduced order model, but it does not work as expected as of AGX Dynamics 2.42.
        # The above call to setTrackImplementation() is required to enable the reduced order model. After that, the following call is redundant.
        # setEnableFullDegreeModel() can however be used to toggle between the two models at runtime.
        # track.setEnableFullDegreeModel(False)

        tp: agxVehicle.TrackProperties = track.getProperties()

        # --- Common properties ---
        tp.setBendingStiffness(12, agxVehicle.TrackProperties.Axis_LATERAL)
        tp.setBendingStiffness(1e11, agxVehicle.TrackProperties.Axis_VERTICAL)
        # tp.setTensileStiffness(5.0e8)
        tp.setTensileStiffness(1e9)
        tp.setTensileAttenuation(3.0)

        # --- Full degree model properties ---
        tp.setStabilizingHingeFrictionParameter(2)
        tp.setMinStabilizingHingeNormalForce(9e4)
        tp.setEnableOnInitializeTransformNodesToWheels(True)
        tp.setTransformNodesToWheelsOverlap(1e-3)

        # Merge/Split
        tp.setNumNodesIncludedInAverageDirection(2)
        merge_threshold = math.cos(math.radians(95))
        split_threshold = math.cos(math.radians(120))

        tp.setNodesToWheelsMergeThreshold(merge_threshold)
        tp.setNodesToWheelsSplitThreshold(split_threshold)

        # HingeRange
        tp.setEnableHingeRange(True)
        tp.setHingeRangeRange(math.radians(-75), math.radians(20))

        # NodeMerge
        imp: agxVehicle.TrackInternalMergeProperties = track.getInternalMergeProperties()
        imp.setEnableMerge(True)
        imp.setEnableLockToReachMergeCondition(False)
        imp.setNumNodesPerMergeSegment(3)
        imp.setMaxAngleMergeCondition(1e-4)
        imp.setContactReduction(agxVehicle.TrackInternalMergeProperties.MODERATE)
        imp.setLockToReachMergeConditionCompliance(1e-11)
        imp.setLockToReachMergeConditionAttenuation(3)

        # --- Reduced order model properties ---
        # reduced_order_properties: agxVehicle.ReducedOrderTrackProperties = track_implementation.asReducedOrder().getProperties()
        # Default values appear to be appropriate, no need to set anything here

    set_track_shoe_visual(track_l)
    set_track_shoe_visual(track_r)


def setup_slew_lock_system(bulldozer: agxSDK.Assembly):
    hinge_slew = bulldozer.getConstraint1DOF("Hinge_Slew")
    hinge_slew_motor1d: agx.Motor1D = hinge_slew.getMotor1D()
    hinge_slew_lock1d: agx.LockController = hinge_slew.getLock1D()

    def handle_brake(timestamp):
        def is_zero(value):
            return math.isclose(value, 0.0, abs_tol=0.001)

        if not hinge_slew_motor1d.getEnable():
            return
        target_speed = hinge_slew_motor1d.getSpeed()
        current_speed = hinge_slew.getCurrentSpeed()

        hinge_slew_lock1d.setEnable(False)
        if is_zero(current_speed) and is_zero(target_speed):
            hinge_slew_lock1d.setEnable(True)
            hinge_slew_lock1d.setPosition(hinge_slew.getAngle())

    StepEventCallback.preCallback(handle_brake)


def setup_wheel_material(bulldozer: agxSDK.Assembly, mt_wheel):
    for rb in bulldozer.getRigidBodies():
        if any(kw in rb.getName() for kw in ["Sprocket", "Idler", "Roller"]):
            agxUtil.setBodyMaterial(rb, mt_wheel)


def setup_track_material(bulldozer: agxSDK.Assembly, mat_track, cmat: agx.ContactMaterial):
    # Set track material
    track_l, track_r = get_tracks(bulldozer)
    for track in [track_l, track_r]:
        track.setMaterial(mat_track)

    # Set friction model
    observer_frame: agx.ObserverFrame = bulldozer.getObserverFrame("TF_Origin_Model")

    # Assume normalForceMagnitude = mass * gravity_acceleration * normal_force_multiplier
    machine_mass = 23500
    gravity = math.fabs(simulation().getUniformGravity().z())
    num_ground_contact_track_nodes = 2 * 18
    normal_force = machine_mass * gravity / num_ground_contact_track_nodes
    friction_model = agxVehicle.TrackBoxFrictionModel(agx.FrictionModel.DIRECT, normal_force, True)
    # friction_model = agxVehicle.TrackIterativeProjectedConeFrictionModel(agx.FrictionModel.DIRECT)
    cmat.setFrictionModel(friction_model)

def get_tracks(bulldozer: agxSDK.Assembly) -> tuple[agxVehicle.Track, agxVehicle.Track]:
    """Returns a tuple containing the left and right track of the bulldozer, in that order."""
    track_l_assembly: agxSDK.Assembly = bulldozer.getAssembly("Track_L")
    track_r_assembly: agxSDK.Assembly = bulldozer.getAssembly("Track_R")
    track_l: agxVehicle.Track = agxVehicle.Track.find(simulation(), track_l_assembly.getUuid())
    track_r: agxVehicle.Track = agxVehicle.Track.find(simulation(), track_r_assembly.getUuid())
    return track_l, track_r


def setup_terrain_shovel(bulldozer: agxSDK.Assembly):
    import agxTerrain
    rb_blade = bulldozer.getRigidBody("RB_Blade")
    tf_top_edge_begin = bulldozer.getObserverFrame("TF_TopEdgeBegin")
    tf_top_edge_end = bulldozer.getObserverFrame("TF_TopEdgeEnd")
    tf_cutting_edge_begin = bulldozer.getObserverFrame("TF_CuttingEdgeBegin")
    tf_cutting_edge_end = bulldozer.getObserverFrame("TF_CuttingEdgeEnd")
    tf_cutting_direction = bulldozer.getObserverFrame("TF_CuttingDirection")

    top_edge = agx.Line(tf_top_edge_begin.getLocalPosition(), tf_top_edge_end.getLocalPosition())
    cutting_edge = agx.Line(tf_cutting_edge_begin.getLocalPosition(), tf_cutting_edge_end.getLocalPosition())
    cutting_direction_world = tf_cutting_direction.transformVectorToWorld(agx.Vec3.X_AXIS())
    cutting_direction = rb_blade.getFrame().transformVectorToLocal(cutting_direction_world)

    shovel = agxTerrain.Shovel(rb_blade, top_edge, cutting_edge, cutting_direction)
    shovel_settings: agxTerrain.ShovelSettings = shovel.getSettings()
    shovel_settings.setNumberOfTeeth(0)
    # shovel_settings.setToothLength(201.5687 * 1e-3)
    # shovel_settings.setToothMaximumRadius(math.sqrt(9141.9103 * 1e-6 / agx.PI))
    # shovel_settings.setToothMinimumRadius(math.sqrt(2419.9957 * 1e-6 / agx.PI))

    simulation().add(shovel)
    return shovel


def setup_balljoint_range_limit(bulldozer: agxSDK.Assembly):
    balljoint_names = ["BallJoint_EqualizerBar_L", "BallJoint_EqualizerBar_R", "BallJoint_CFrame_AngleCylinderTube_L",
                       "BallJoint_CFrame_AngleCylinderTube_R",
                       "BallJoint_CFrame_TiltCylinderTube", "BallJoint_CFrame_DogBone"]
    for joint_name in balljoint_names:
        joint: agx.BallJoint = bulldozer.getConstraint(joint_name).asBallJoint()
        if not joint:
            assert joint
        trc: agx.TwistRangeController = joint.getTwistRangeController()
        trc.setEnable(True)
        range_rad = agx.degreesToRadians(10)
        trc.setRange(agx.RangeReal(range_rad))


def add_bulldozer():
    # Load an bulldozer agx file
    bulldozer = agxSDK.Assembly()
    if not agxOSG.readFile(g_agx_file_path, simulation(), root(), bulldozer):
        raise Exception("Unable to load model: " + g_agx_file_path)

    setup_balljoint_range_limit(bulldozer)

    # setup_slew_lock_system(bulldozer)
    attach_tracks(bulldozer)
    return bulldozer


def buildScene1():
    add_bulldozer()

    application().setAutoStepping(False)

    eye = agx.Vec3(2.8976305330906644E+00, 1.6718488143031252E+01, 3.8321300958064648E+00)
    center = agx.Vec3(6.4849247247395725E-01, 1.3679887760401846E-01, 2.7364818354149665E+00)
    up = agx.Vec3(0.0008, -0.0660, 0.9978)
    application().setCameraHome(eye, center, up)


# Entry point when this script is used with agxViewer
def buildScene():
    scene_file = application().getArguments().getArgumentName(1)
    application().addScene(scene_file, "buildScene1", ord('1'))

    buildScene1()


# Entry point when this script is started with ros2
def main():
    sys.argv[0] = Path(__file__).resolve()
    init = init_app(name="__main__", scenes=[(buildScene, '1')])


# Entry point when this script is started with python executable
if __name__ == "__main__":
    main()
