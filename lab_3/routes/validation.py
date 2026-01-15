from __future__ import annotations

from typing import Optional, Tuple, Type, TypeVar

from flask import request
from pydantic import BaseModel, ValidationError


T = TypeVar("T", bound=BaseModel)


def parse_body(model_cls: Type[T]) -> Tuple[Optional[T], Optional[dict], Optional[int]]:
    data = request.get_json(silent=True)
    if data is None:
        return None, {"error": "Отсутствует JSON тело запроса"}, 400

    try:
        return model_cls.model_validate(data), None, None
    except ValidationError as exc:
        return None, {"error": "Ошибка валидации", "details": exc.errors()}, 400
