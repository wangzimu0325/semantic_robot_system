# 追加内容到 ai2thor_adapter.py
append_code = '''

    def pickup_and_place(self, object_name, target_location_cn):
        if self.controller is None:
            return {"success": False, "error": "AI2-THOR 未初始化"}
        obj = self._find_object_by_name(object_name)
        if obj is None:
            return {"success": False, "error": "找不到物品: " + object_name}
        object_id = obj["objectId"]
        frames = []
        try:
            pos = obj.get("position", {})
            if pos:
                self.controller.step(
                    action="Teleport",
                    position={"x": pos["x"], "y": pos.get("y", 0.9), "z": pos["z"] + 1.0},
                    rotation={"x": 0, "y": 0, "z": 0}, horizon=30)
                frames.append(self.get_current_frame_base64())
            event = self.controller.step(action="PickupObject", objectId=object_id, forceAction=True)
            pickup_ok = event.metadata.get("lastActionSuccess", False)
            frames.append(self.get_current_frame_base64())
            receptacle = self._find_receptacle(target_location_cn)
            place_ok = False
            if receptacle and pickup_ok:
                rec_pos = receptacle.get("position", {})
                if rec_pos:
                    self.controller.step(
                        action="Teleport",
                        position={"x": rec_pos["x"], "y": rec_pos.get("y", 0.9), "z": rec_pos["z"] + 1.0},
                        rotation={"x": 0, "y": 0, "z": 0}, horizon=30)
                    frames.append(self.get_current_frame_base64())
                event = self.controller.step(
                    action="PutObject", objectId=receptacle["objectId"],
                    forceAction=True, placeStationary=True)
                place_ok = event.metadata.get("lastActionSuccess", False)
            elif pickup_ok:
                self.controller.step("DropHandObject", forceAction=True)
                place_ok = True
            frames.append(self.get_current_frame_base64())
            if pickup_ok:
                self._placed_objects[object_id] = target_location_cn
            return {
                "success": pickup_ok, "object_id": object_id, "object_name": object_name,
                "target_location": target_location_cn, "pickup_success": pickup_ok,
                "place_success": place_ok, "frames": [f for f in frames if f],
                "frame_base64": self.get_current_frame_base64(),
                "visible_objects": self.list_pickupable_objects(12),
                "agent_pose": self.get_agent_pose(),
                "placed_count": len(self._placed_objects),
                "remaining": len(self._get_pickupable_objects()),
            }
        except Exception as e:
            self.last_error = str(e)
            return {"success": False, "error": str(e), "frame_base64": self.get_current_frame_base64()}

    def _find_object_by_name(self, name):
        if self.controller is None or self.controller.last_event is None:
            return None
        meta = self.controller.last_event.metadata or {}
        name_lower = name.lower()
        for obj in meta.get("objects", []):
            if obj.get("objectId") in self._placed_objects or not obj.get("pickupable"):
                continue
            obj_name = (obj.get("name", "") + " " + obj.get("objectType", "")).lower()
            if name_lower in obj_name:
                return obj
        for obj in meta.get("objects", []):
            if obj.get("objectId") in self._placed_objects or not obj.get("pickupable"):
                continue
            obj_type = obj.get("objectType", "").lower()
            if any(p in obj_type for p in name_lower.split("_") if len(p) > 2):
                return obj
        return None

    def _find_receptacle(self, target_cn):
        if self.controller is None or self.controller.last_event is None:
            return None
        en_types = [k for k, v in RECEPTACLE_MAP.items() if v == target_cn]
        meta = self.controller.last_event.metadata or {}
        candidates = [o for o in meta.get("objects", []) if o.get("receptacle") and o.get("objectType") in en_types]
        if candidates:
            candidates.sort(key=lambda x: x.get("distance") or 999)
            return candidates[0]
        return None

    def navigate(self, action_key):
        if self.controller is None:
            return {"success": False, "error": "AI2-THOR 未初始化"}
        thor_action = NAV_ACTIONS.get(action_key)
        if not thor_action:
            return {"success": False, "error": "不支持的导航动作: " + action_key}
        try:
            event = self.controller.step(action=thor_action)
            meta = event.metadata or {}
            success = bool(meta.get("lastActionSuccess", False))
            return {
                "success": success, "backend": "ai2thor",
                "action": action_key, "thor_action": thor_action,
                "frame_base64": self.get_current_frame_base64(),
                "agent_pose": self.get_agent_pose(),
                "visible_objects": self.list_pickupable_objects(12),
                "error": meta.get("errorMessage") if not success else None,
            }
        except Exception as e:
            self.last_error = str(e)
            return {"success": False, "error": str(e)}

    def generate_demo_navigation_trace(self, commands=None):
        if self.controller is None:
            return []
        trace = []
        for action_key in ["rotate_right", "move_ahead", "rotate_left", "move_ahead"]:
            result = self.navigate(action_key)
            result["demo_reason"] = "探索导航 " + action_key
            trace.append(result)
            if not result.get("success"):
                break
        return trace


_adapter_instance = None

def get_ai2thor_adapter():
    global _adapter_instance
    if _adapter_instance is None:
        _adapter_instance = AI2THORAdapter()
    return _adapter_instance
'''

target = '/mnt/c/Users/Administrator/Desktop/ue4/semantic_comm_system/semantic_comm_system/modules/ai2thor_adapter.py'
with open(target, 'a', encoding='utf-8') as f:
    f.write(append_code)
print('append_done')
