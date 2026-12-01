import math
from enum import StrEnum

from pydantic import BaseModel, Field

from app.schemas.vision import FaceDetection


class AttentionStatus(StrEnum):
    FOCUSED = "FOCUSED"
    LOOKING_LEFT = "LOOKING_LEFT"
    LOOKING_RIGHT = "LOOKING_RIGHT"
    LOOKING_DOWN = "LOOKING_DOWN"
    LOOKING_UP = "LOOKING_UP"


class HeadPoseResult(BaseModel):
    yaw_deg: float = Field(..., description="Horizontal head turn in degrees (+ right / - left in camera frame)")
    pitch_deg: float = Field(..., description="Vertical head tilt in degrees (+ up / - down)")
    roll_deg: float = Field(..., description="In-plane head tilt in degrees")
    attention_status: AttentionStatus = Field(default=AttentionStatus.FOCUSED)
    is_looking_away: bool = Field(default=False)
    deviation_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Normalized magnitude of off-screen gaze/pose deviation [0, 1]",
    )


class HeadPoseEstimator:
    """
    Lightweight 5-landmark geometric head pose and off-screen gaze estimator
    tailored for AI interview proctoring (detects looking left/right/up/down
    at second screens, phones, or notes).
    """

    def __init__(
        self,
        max_yaw_deg: float = 17.0,
        max_pitch_up_deg: float = 16.0,
        max_pitch_down_deg: float = 15.0,
    ) -> None:
        self.max_yaw_deg = max_yaw_deg
        self.max_pitch_up_deg = max_pitch_up_deg
        self.max_pitch_down_deg = max_pitch_down_deg

    def estimate(self, face: FaceDetection) -> HeadPoseResult:
        lm = face.landmarks

        eye_dx = lm.left_eye.x - lm.right_eye.x
        eye_dy = lm.left_eye.y - lm.right_eye.y
        eye_span = math.hypot(eye_dx, eye_dy)

        if eye_span < 5.0:
            return HeadPoseResult(
                yaw_deg=0.0,
                pitch_deg=0.0,
                roll_deg=0.0,
                attention_status=AttentionStatus.FOCUSED,
                is_looking_away=False,
                deviation_score=0.0,
            )

        eye_mid_x = (lm.left_eye.x + lm.right_eye.x) / 2.0
        eye_mid_y = (lm.left_eye.y + lm.right_eye.y) / 2.0
        mouth_mid_y = (lm.left_mouth_corner.y + lm.right_mouth_corner.y) / 2.0

        # Yaw from horizontal nose displacement relative to inter-ocular span
        dx_ratio = (lm.nose_tip.x - eye_mid_x) / eye_span
        yaw_deg = max(-75.0, min(75.0, dx_ratio * 65.0))

        # Pitch from nose vertical placement between eye midpoint and mouth midpoint
        vert_span = max(5.0, mouth_mid_y - eye_mid_y)
        nose_ratio = (lm.nose_tip.y - eye_mid_y) / vert_span
        pitch_deg = max(-60.0, min(60.0, (0.50 - nose_ratio) * 90.0))

        # Roll from eye-line slope
        roll_deg = math.degrees(math.atan2(eye_dy, max(1e-4, abs(eye_dx))))

        # Determine dominant off-screen direction if thresholds exceeded
        yaw_exceed = max(0.0, abs(yaw_deg) - self.max_yaw_deg)
        pitch_down_exceed = max(0.0, (-pitch_deg) - self.max_pitch_down_deg)
        pitch_up_exceed = max(0.0, pitch_deg - self.max_pitch_up_deg)

        status = AttentionStatus.FOCUSED
        is_looking_away = False

        if yaw_exceed > 0.0 or pitch_down_exceed > 0.0 or pitch_up_exceed > 0.0:
            is_looking_away = True
            if yaw_exceed >= max(pitch_down_exceed, pitch_up_exceed):
                status = AttentionStatus.LOOKING_RIGHT if yaw_deg > 0 else AttentionStatus.LOOKING_LEFT
            elif pitch_down_exceed >= pitch_up_exceed:
                status = AttentionStatus.LOOKING_DOWN
            else:
                status = AttentionStatus.LOOKING_UP

        # Normalized [0, 1] deviation score
        yaw_norm = abs(yaw_deg) / max(1.0, self.max_yaw_deg * 2.0)
        pitch_norm = abs(pitch_deg) / max(1.0, self.max_pitch_down_deg * 2.0)
        deviation_score = min(1.0, max(yaw_norm, pitch_norm))

        return HeadPoseResult(
            yaw_deg=round(yaw_deg, 1),
            pitch_deg=round(pitch_deg, 1),
            roll_deg=round(roll_deg, 1),
            attention_status=status,
            is_looking_away=is_looking_away,
            deviation_score=round(deviation_score, 2),
        )
