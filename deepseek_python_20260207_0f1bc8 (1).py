"""
نظام باتل رويال متقدم - تصميم احترافي
هذا نموذج أولي يوضح المكونات الأساسية للعبة
"""

import random
import time
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
from enum import Enum

class PlayerState(Enum):
    ALIVE = "حي"
    DEAD = "ميت"
    DISCONNECTED = "غير متصل"

class WeaponType(Enum):
    ASSAULT_RIFLE = "بندقية هجومية"
    SNIPER = "بندقية قنص"
    SHOTGUN = "بندقية صيد"
    SMG = "بندقية رشاشة"
    PISTOL = "مسدس"

@dataclass
class Weapon:
    name: str
    weapon_type: WeaponType
    damage: int
    ammo: int
    max_ammo: int
    reload_time: float

@dataclass
class Player:
    id: int
    name: str
    health: int
    shield: int
    position: Tuple[float, float, float]
    inventory: List[Weapon]
    active_weapon: Optional[Weapon]
    state: PlayerState
    kills: int
    
    def take_damage(self, damage: int) -> bool:
        """تطبيق ضرر على اللاعب وإرجاع True إذا مات"""
        if self.shield > 0:
            shield_damage = min(self.shield, damage)
            self.shield -= shield_damage
            damage -= shield_damage
        
        self.health -= damage
        
        if self.health <= 0:
            self.state = PlayerState.DEAD
            return True
        return False

class BattleRoyaleGame:
    def __init__(self, map_size: float = 1000.0, max_players: int = 100):
        self.map_size = map_size
        self.max_players = max_players
        self.players: Dict[int, Player] = {}
        self.alive_players: List[int] = []
        self.game_started = False
        self.game_over = False
        self.safe_zone_radius = map_size * 0.8
        self.storm_radius = map_size
        self.storm_damage = 1
        self.phase = 1
        
        # عناصر اللعبة
        self.weapons_pool = [
            Weapon("AK-47", WeaponType.ASSAULT_RIFLE, 30, 30, 90, 2.5),
            Weapon("AWP", WeaponType.SNIPER, 100, 10, 30, 3.5),
            Weapon("M4A1", WeaponType.ASSAULT_RIFLE, 25, 30, 90, 2.0),
            Weapon("Pump Shotgun", WeaponType.SHOTGUN, 50, 8, 32, 3.0),
        ]
    
    def add_player(self, player_name: str) -> int:
        """إضافة لاعب جديد للعبة"""
        if len(self.players) >= self.max_players:
            raise Exception("اللعبة ممتلئة")
        
        player_id = len(self.players) + 1
        
        # وضع بداية عشوائي
        spawn_x = random.uniform(100, self.map_size - 100)
        spawn_y = random.uniform(100, self.map_size - 100)
        
        # إنشاء اللاعب
        player = Player(
            id=player_id,
            name=player_name,
            health=100,
            shield=0,
            position=(spawn_x, spawn_y, 0),
            inventory=[],
            active_weapon=None,
            state=PlayerState.ALIVE,
            kills=0
        )
        
        # إضافة سلاح عشوائي للمخزون
        initial_weapon = random.choice(self.weapons_pool)
        player.inventory.append(initial_weapon)
        player.active_weapon = initial_weapon
        
        self.players[player_id] = player
        self.alive_players.append(player_id)
        
        return player_id
    
    def start_game(self):
        """بدء اللعبة"""
        if len(self.players) < 2:
            raise Exception("تحتاج على الأقل لاعبان لبدء اللعبة")
        
        self.game_started = True
        print(f"بدأت لعبة باتل رويال مع {len(self.players)} لاعبين!")
        self.game_loop()
    
    def move_player(self, player_id: int, direction: Tuple[float, float]):
        """تحريك لاعب في اتجاه معين"""
        if not self.game_started or self.game_over:
            return False
        
        player = self.players.get(player_id)
        if not player or player.state != PlayerState.ALIVE:
            return False
        
        # حساب الموقع الجديد
        speed = 5.0  # سرعة الحركة
        new_x = player.position[0] + direction[0] * speed
        new_y = player.position[1] + direction[1] * speed
        
        # التأكد من عدم الخروج عن حدود الخريطة
        new_x = max(0, min(self.map_size, new_x))
        new_y = max(0, min(self.map_size, new_y))
        
        player.position = (new_x, new_y, player.position[2])
        
        # التحقق من الضرر بسبب العاصفة
        distance_from_center = ((new_x - self.map_size/2)**2 + (new_y - self.map_size/2)**2)**0.5
        
        if distance_from_center > self.safe_zone_radius:
            player.take_damage(self.storm_damage)
            if player.state == PlayerState.DEAD:
                self.alive_players.remove(player_id)
                print(f"{player.name} مات بسبب العاصفة!")
        
        return True
    
    def player_shoot(self, shooter_id: int, target_id: int) -> bool:
        """لاعب يطلق النار على لاعب آخر"""
        if not self.game_started or self.game_over:
            return False
        
        shooter = self.players.get(shooter_id)
        target = self.players.get(target_id)
        
        if not shooter or not target:
            return False
        
        if (shooter.state != PlayerState.ALIVE or 
            target.state != PlayerState.ALIVE or
            not shooter.active_weapon or
            shooter.active_weapon.ammo <= 0):
            return False
        
        # التحقق من المدى
        distance = self.calculate_distance(shooter.position, target.position)
        max_range = 50 if shooter.active_weapon.weapon_type == WeaponType.SHOTGUN else 200
        
        if distance > max_range:
            return False
        
        # استخدام الذخيرة
        shooter.active_weapon.ammo -= 1
        
        # حساب الضرر (مع تقليل حسب المسافة)
        damage_reduction = min(1.0, distance / max_range)
        actual_damage = int(shooter.active_weapon.damage * (1 - damage_reduction * 0.5))
        
        # تطبيق الضرر
        is_dead = target.take_damage(actual_damage)
        
        if is_dead:
            shooter.kills += 1
            self.alive_players.remove(target_id)
            print(f"{shooter.name} قتل {target.name}! (القتل رقم {shooter.kills})")
            
            # التحقق من فوز اللاعب
            if len(self.alive_players) == 1:
                self.end_game(self.alive_players[0])
        
        return True
    
    def calculate_distance(self, pos1: Tuple[float, float, float], pos2: Tuple[float, float, float]) -> float:
        """حساب المسافة بين موقعين"""
        return ((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2 + (pos1[2] - pos2[2])**2)**0.5
    
    def shrink_safe_zone(self):
        """تقلص منطقة الأمان"""
        self.phase += 1
        shrink_amount = self.map_size * 0.15
        
        if self.safe_zone_radius - shrink_amount > self.map_size * 0.1:
            self.safe_zone_radius -= shrink_amount
        
        # زيادة ضرر العاصفة
        self.storm_damage = min(10, self.storm_damage + 1)
        
        print(f"المرحلة {self.phase}: منطقة الأمان تتقلص! (القطر: {self.safe_zone_radius:.0f})")
    
    def game_loop(self):
        """الحلقة الرئيسية للعبة"""
        phase_timer = 0
        phase_duration = 60  # ثانية لكل مرحلة
        
        while not self.game_over and self.game_started:
            time.sleep(1)  # محاكاة تحديث اللعبة
            phase_timer += 1
            
            # تقلص منطقة الأمان كل فترة
            if phase_timer >= phase_duration and len(self.alive_players) > 1:
                self.shrink_safe_zone()
                phase_timer = 0
            
            # عرض حالة اللعبة
            if phase_timer % 30 == 0:  # كل 30 ثانية
                print(f"\nاللاعبون الأحياء: {len(self.alive_players)}")
                print(f"منطقة الأمان: {self.safe_zone_radius:.0f}")
    
    def end_game(self, winner_id: int):
        """إنهاء اللعبة وإعلان الفائز"""
        self.game_over = True
        winner = self.players.get(winner_id)
        
        if winner:
            print(f"\n{'='*50}")
            print(f"🎉 فاز {winner.name} في لعبة الباتل رويال! 🎉")
            print(f"عدد القتلى: {winner.kills}")
            print(f"{'='*50}")
            
            # عرض لوحة المتصدرين
            self.show_leaderboard()
    
    def show_leaderboard(self):
        """عرض لوحة المتصدرين"""
        print("\n📊 لوحة المتصدرين:")
        print("-" * 30)
        
        sorted_players = sorted(
            self.players.values(), 
            key=lambda p: (p.kills, 0 if p.state == PlayerState.ALIVE else 1),
            reverse=True
        )
        
        for i, player in enumerate(sorted_players[:10], 1):
            status = "👑" if player.state == PlayerState.ALIVE else "💀"
            print(f"{i}. {player.name}: {player.kills} قتلى {status}")

# نموذج استخدام
def main():
    """دالة تشغيل اللعبة الرئيسية"""
    game = BattleRoyaleGame(max_players=10)
    
    # إضافة لاعبين
    players = ["أحمد", "محمد", "خالد", "سارة", "فاطمة", "علي", "نور", "يوسف", "لمى", "عمر"]
    
    for player_name in players:
        try:
            game.add_player(player_name)
            print(f"تم إضافة اللاعب: {player_name}")
        except Exception as e:
            print(str(e))
    
    # بدء اللعبة
    input("\nاضغط Enter لبدء اللعبة...")
    game.start_game()

if __name__ == "__main__":
    main()