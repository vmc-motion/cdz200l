# Copyright VMC Motion Technologies Co., Ltd.
# Licensed under the Apache-2.0 license. See LICENSE.

# AGX Dynamics imports
import agx
import agxSDK
import agxVehicle

from agxPythonModules.utils.callbacks import (
    KeyboardCallback as Input,
    GamepadCallback as Gamepad,
)
from agxPythonModules.utils.environment import simulation

max_speeds = {
    'Prismatic_Lift': 0.933708999,
    'Prismatic_Angle_L': 0.933708999,
    'Prismatic_Angle_R': 0.933708999,
    'Prismatic_Tilt': 0.59757376,
    'Hinge_Sprocket': 6.356092722,
}


def _set_speed(joint: agx.Constraint1DOF, throttle: float):
    target_speed = throttle * max_speeds[joint.getName()]
    motor1d: agx.Motor1D = joint.getMotor1D()
    motor1d.setSpeed(target_speed)


def _set_sprocket_speed(joint: agx.Hinge, throttle: float):
    speed = throttle * max_speeds['Hinge_Sprocket']
    joint.getMotor1D().setSpeed(speed)


def handle_stick_dead_zone(raw_value):
    dead_zone = 0.3
    abs_raw_value = abs(raw_value)
    if abs_raw_value <= dead_zone:
        return 0
    sign = 1.0 if raw_value > 0.0 else -1.0
    return sign * (abs_raw_value - dead_zone) / (1 - dead_zone)


def is_stick_moved(value, delta_value):
    if abs(value) > 0.0:
        return True
    if abs(delta_value) > 0.0:
        return True
    return False


def _set_speed_by_gamepad(joint: agx.Constraint1DOF, throttle: float, delta_throttle):
    throttle = handle_stick_dead_zone(throttle)
    if not is_stick_moved(throttle, delta_throttle):
        return
    _set_speed(joint, throttle)


def _set_sprocket_speed_by_gamepad(joint: agx.Hinge, throttle: float, delta_throttle: float):
    throttle = handle_stick_dead_zone(throttle)
    if not is_stick_moved(throttle, delta_throttle):
        return
    _set_sprocket_speed(joint, throttle)


def switch_track_model(tracks: list[agxVehicle.Track]):
    enable = not tracks[0].getEnableFullDegreeModel()
    for track in tracks:
        track.setEnableFullDegreeModel(enable)
    print(f"Switched track model to {"Full degree" if enable else "Reduced order"}.")

class bulldozerKeyboardControl(agxSDK.GuiEventListener):
    def __init__(self, bulldozer: agxSDK.Assembly):
        super().__init__(agxSDK.GuiEventListener.KEYBOARD)
        self.prismatic_lift = bulldozer.getConstraint1DOF("Prismatic_Lift")
        self.prismatic_angle_l = bulldozer.getConstraint1DOF("Prismatic_Angle_L")
        self.prismatic_angle_r = bulldozer.getConstraint1DOF("Prismatic_Angle_R")
        self.prismatic_tilt = bulldozer.getConstraint1DOF("Prismatic_Tilt")
        self.sprocket_joint_l = bulldozer.getConstraint1DOF("Hinge_Sprocket_L")
        self.sprocket_joint_r = bulldozer.getConstraint1DOF("Hinge_Sprocket_R")
        self.track_l: agxVehicle.Track = agxVehicle.Track.find(simulation(), "Track_L")
        self.track_r: agxVehicle.Track = agxVehicle.Track.find(simulation(), "Track_R")

    def keyboard(self, key, x, y, alt, down):
        handled = False
        throttle = 0.6 if down else 0

        # Move forward
        if key == Input.KEY_Up:
            _set_sprocket_speed(self.sprocket_joint_l, throttle)
            _set_sprocket_speed(self.sprocket_joint_r, throttle)
            handled = True
        # Move backward
        if key == Input.KEY_Down:
            _set_sprocket_speed(self.sprocket_joint_l, -throttle)
            _set_sprocket_speed(self.sprocket_joint_r, -throttle)
            handled = True
        # Turn left
        if key == Input.KEY_Left:
            _set_sprocket_speed(self.sprocket_joint_l, -throttle)
            _set_sprocket_speed(self.sprocket_joint_r, throttle)
            handled = True
        # Turn right
        if key == Input.KEY_Right:
            _set_sprocket_speed(self.sprocket_joint_l, throttle)
            _set_sprocket_speed(self.sprocket_joint_r, -throttle)
            handled = True

        # Lift
        if key == ord('j'):
            _set_speed(self.prismatic_lift, -throttle)
            handled = True
        if key == ord('k'):
            _set_speed(self.prismatic_lift, throttle)
            handled = True
        # Tilt
        if key == ord('a'):
            _set_speed(self.prismatic_tilt, throttle)
            handled = True
        if key == ord('s'):
            _set_speed(self.prismatic_tilt, -throttle)
            handled = True
        # Angle
        if key == ord('m'):
            _set_speed(self.prismatic_angle_l, throttle)
            _set_speed(self.prismatic_angle_r, -throttle)
            handled = True
        if key == ord(','):
            _set_speed(self.prismatic_angle_l, -throttle)
            _set_speed(self.prismatic_angle_r, throttle)
            handled = True

        if key == ord('q') and down:
            switch_track_model([self.track_l, self.track_r])
            handled = True

        return handled


def _setup_keyboard(bulldozer: agxSDK.Assembly):
    simulation().addEventListener(bulldozerKeyboardControl(bulldozer))


def _setup_gamepad(bulldozer: agxSDK.Assembly):
    if Gamepad.instance() is None:
        print("WARNING: Gamepad controls deactivated.")

    prismatic_lift = bulldozer.getConstraint1DOF("Prismatic_Lift")
    prismatic_angle_l = bulldozer.getConstraint1DOF("Prismatic_Angle_L")
    prismatic_angle_r = bulldozer.getConstraint1DOF("Prismatic_Angle_R")
    prismatic_tilt = bulldozer.getConstraint1DOF("Prismatic_Tilt")
    sprocket_joint_l = bulldozer.getConstraint1DOF("Hinge_Sprocket_L")
    sprocket_joint_r = bulldozer.getConstraint1DOF("Hinge_Sprocket_R")
    track_l: agxVehicle.Track = agxVehicle.Track.find(simulation(), "Track_L")
    track_r: agxVehicle.Track = agxVehicle.Track.find(simulation(), "Track_R")

    # Bind events to the pov buttons
    def bind_gamepad_axis(axis: Gamepad.Axis, callback, name=""):
        name = f"Axis.{axis.name}.{name}"
        Gamepad.bind(name=name, axis=axis, callback=callback)

    def bind_gamepad_button(button: Gamepad.Button, callback):
        name = f"Button.{button.name}"
        Gamepad.bind(name=name, button=button, callback=callback)

    def control_prismatic_angle(axis_data):
        _set_speed_by_gamepad(prismatic_angle_l, -axis_data.value, axis_data.delta)
        _set_speed_by_gamepad(prismatic_angle_r, axis_data.value, axis_data.delta)

    # Lift
    bind_gamepad_axis(Gamepad.Axis.LeftVertical,
                      lambda axis_data: _set_speed_by_gamepad(prismatic_lift, -axis_data.value, axis_data.delta))
    bind_gamepad_axis(Gamepad.Axis.RightVertical,
                      lambda axis_data: _set_speed_by_gamepad(prismatic_lift, -axis_data.value, axis_data.delta))

    # Angle
    bind_gamepad_axis(Gamepad.Axis.RightHorizontal, control_prismatic_angle)

    # Tilt
    bind_gamepad_axis(Gamepad.Axis.LeftHorizontal,
                      lambda axis_data: _set_speed_by_gamepad(prismatic_tilt, -axis_data.value, axis_data.delta))

    # Left forward
    bind_gamepad_button(Gamepad.Button.LeftBumper,
                        lambda button_data: _set_sprocket_speed_by_gamepad(sprocket_joint_l,
                                                                           1.0 if button_data.down else 0.0, 1.0))
    # Right forward
    bind_gamepad_button(Gamepad.Button.RightBumper,
                        lambda button_data: _set_sprocket_speed_by_gamepad(sprocket_joint_r,
                                                                           1.0 if button_data.down else 0.0, 1.0))
    # Left backward
    bind_gamepad_axis(Gamepad.Axis.LeftTrigger,
                      lambda axis_data: _set_sprocket_speed_by_gamepad(sprocket_joint_l, -axis_data.value,
                                                                       axis_data.delta))
    # Right backward
    bind_gamepad_axis(Gamepad.Axis.RightTrigger,
                      lambda axis_data: _set_sprocket_speed_by_gamepad(sprocket_joint_r, -axis_data.value,
                                                                       axis_data.delta))

    # Switch track model
    track_switch_pending = False

    def process_track_switches(_x, _y):
        nonlocal track_switch_pending
        if track_switch_pending:
            track_switch_pending = False
            switch_track_model([track_l, track_r])

    # switching to the reduced order model from the gamepad callback directly will crash the simulation due to timing issues.
    # Therefore, we set a flag and process the switch in the main simulation loop.
    Input.updateCallback(process_track_switches)

    def handle_track_model_button(button_data):
        nonlocal track_switch_pending
        if button_data.isKeyUp:
            track_switch_pending = True

    bind_gamepad_button(Gamepad.Button.Y, handle_track_model_button)


def setup_keyboard_gamepad_speed_control(bulldozer: agxSDK.Assembly):
    prismatic_lift = bulldozer.getConstraint1DOF("Prismatic_Lift")
    prismatic_angle_l = bulldozer.getConstraint1DOF("Prismatic_Angle_L")
    prismatic_angle_r = bulldozer.getConstraint1DOF("Prismatic_Angle_R")
    prismatic_tilt = bulldozer.getConstraint1DOF("Prismatic_Tilt")
    sprocket_joint_l = bulldozer.getConstraint1DOF("Hinge_Sprocket_L")
    sprocket_joint_r = bulldozer.getConstraint1DOF("Hinge_Sprocket_R")

    for joint in [prismatic_lift, prismatic_angle_l, prismatic_angle_r, prismatic_tilt, sprocket_joint_l,
                  sprocket_joint_r]:
        joint.getMotor1D().setEnable(True)

    _setup_keyboard(bulldozer)
    _setup_gamepad(bulldozer)
