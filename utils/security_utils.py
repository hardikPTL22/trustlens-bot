def is_owner(user_id: int, owner_ids: list[int]) -> bool:
    return user_id in owner_ids
