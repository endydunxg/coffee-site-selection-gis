from abc import ABC, abstractmethod


class GISPlugin(ABC):
    """Chuẩn chung cho một module phân tích GIS trong pipeline."""

    name = "Plugin GIS"
    order = 0

    @abstractmethod
    def render_controls(self, context):
        """Vẽ các widget điều khiển và trả về tham số đã chọn."""
        raise NotImplementedError

    @abstractmethod
    def process(self, context, params):
        """Nhận context, xử lý trên bản sao dữ liệu và trả context mới."""
        raise NotImplementedError

