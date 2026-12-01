import pytest

from app.schemas.vision import BoundingBox, FaceDetection, Landmarks, Point
from app.vision.pose import AttentionStatus, HeadPoseEstimator


def _make_face(
    right_eye: tuple[float, float] = (280.0, 200.0),
    left_eye: tuple[float, float] = (360.0, 200.0),
    nose_tip: tuple[float, float] = (320.0, 250.0),
    right_mouth: tuple[float, float] = (290.0, 300.0),
    left_mouth: tuple[float, float] = (350.0, 300.0),
) -> FaceDetection:
    return FaceDetection(
        bbox=BoundingBox(x=220, y=100, width=200, height=280),
        landmarks=Landmarks(
            right_eye=Point(x=right_eye[0], y=right_eye[1]),
            left_eye=Point(x=left_eye[0], y=left_eye[1]),
            nose_tip=Point(x=nose_tip[0], y=nose_tip[1]),
            right_mouth_corner=Point(x=right_mouth[0], y=right_mouth[1]),
            left_mouth_corner=Point(x=left_mouth[0], y=left_mouth[1]),
        ),
        confidence=0.95,
        raw_face=[],
    )


@pytest.mark.unit
def test_pose_focused() -> None:
    estimator = HeadPoseEstimator()
    pose = estimator.estimate(_make_face())
    assert pose.attention_status == AttentionStatus.FOCUSED
    assert pose.is_looking_away is False
    assert abs(pose.yaw_deg) < 5.0


@pytest.mark.unit
def test_pose_looking_sideways() -> None:
    estimator = HeadPoseEstimator()
    pose_right = estimator.estimate(_make_face(nose_tip=(355.0, 250.0)))
    assert pose_right.is_looking_away is True
    assert pose_right.attention_status == AttentionStatus.LOOKING_RIGHT

    pose_left = estimator.estimate(_make_face(nose_tip=(285.0, 250.0)))
    assert pose_left.is_looking_away is True
    assert pose_left.attention_status == AttentionStatus.LOOKING_LEFT


@pytest.mark.unit
def test_pose_looking_down_at_phone_or_notes() -> None:
    estimator = HeadPoseEstimator()
    pose_down = estimator.estimate(_make_face(nose_tip=(320.0, 278.0)))
    assert pose_down.is_looking_away is True
    assert pose_down.attention_status == AttentionStatus.LOOKING_DOWN


@pytest.mark.unit
def test_pose_looking_up() -> None:
    estimator = HeadPoseEstimator()
    pose_up = estimator.estimate(_make_face(nose_tip=(320.0, 222.0)))
    assert pose_up.is_looking_away is True
    assert pose_up.attention_status == AttentionStatus.LOOKING_UP
