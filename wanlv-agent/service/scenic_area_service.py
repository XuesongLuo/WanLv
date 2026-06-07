from pojo.entity.scenic_area_detection import ScenicAreaDetection


def infer_scenic_name(query: str) -> str | None:
    """兼容旧调用：当前不再由本组件推断景区名称。"""
    return None


def detect_scenic_area(query: str, scenic_area_id: int | None = None) -> ScenicAreaDetection:
    """景区识别占位组件，仅保留接口稳定性。

    重点：景区确认与归属判断不再由这里承担，避免模型调用前产生额外后端请求。
    后续如果有新的景区识别方案，可以在不影响调用方的前提下替换这里。
    """
    if scenic_area_id is not None:
        return ScenicAreaDetection(
            scenic_area_id=scenic_area_id,
            scenic_area_name=None,
            detection_confidence=None,
            need_scenic_area_confirm=False,
            session_type_suggestion="SCENIC_SERVICE",
        )

    return ScenicAreaDetection(
        scenic_area_id=None,
        scenic_area_name=None,
        detection_confidence=None,
        need_scenic_area_confirm=False,
        session_type_suggestion="CONSULTATION",
    )
