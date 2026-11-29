"""공통 효과음 관리. 게임 캔버스가 열린 뒤 처음 재생할 때 로딩한다."""
from pathlib import Path
from time import monotonic
from math import hypot

SOUND_DIR = Path(__file__).resolve().parent / 'assets' / 'sounds'
SFX_ENABLED = True
SFX_VOLUME = 48  # pico2d/SDL_mixer: 0~128
_FILES = {
    'attack': 'attack.wav', 'jump': 'jump.wav',
    'slash': 'power_slash.wav', 'wave': 'sword_wave.wav',
    'windmill': 'windmill.wav', 'hit': 'hit.wav',
    'hurt': 'hurt.wav', 'level_up': 'level_up.wav',
}
_FILES.update({name: name + ".wav" for name in ['slime_jump', 'slime_hurt', 'slime_death', 'wolf_attack', 'wolf_hurt', 'wolf_death', 'rock_throw', 'rock_impact', 'stone_hurt', 'stone_death', 'golem_awaken', 'golem_charge', 'golem_throw', 'golem_quake', 'golem_hurt', 'golem_death', 'player_death', 'quest_reward', 'quest_accept', 'portal', 'stage_clear']})
_MIN_INTERVAL = {'hit': 0.07, 'level_up': 0.25}
_MIN_INTERVAL.update({name: .12 for name in _FILES if name.endswith(("_hurt", "_death", "_jump", "_attack"))})
# 플레이어와 몬스터의 월드 좌표 기준 청취 범위
MONSTER_SOUND_RADIUS = 280
SLIME_JUMP_RADIUS = 150
GOLEM_SOUND_RADIUS = 320
SLIME_JUMP_INTERVAL = 0.40
_listener = None


def set_listener(x, y):
    global _listener
    _listener = (x, y)


def _volume_for(name, x, y):
    base = max(0, min(128, SFX_VOLUME))
    if x is None:
        return base
    if _listener is None or y is None:
        return 0
    radius = (SLIME_JUMP_RADIUS if name == 'slime_jump' else
              GOLEM_SOUND_RADIUS if name.startswith('golem_') else
              MONSTER_SOUND_RADIUS)
    distance = hypot(x - _listener[0], y - _listener[1])
    if distance >= radius:
        return 0
    # 가까운 곳은 최대 음량, 바깥쪽은 부드럽게 감쇠.
    gain = min(1.0, (radius - distance) / (radius * .75))
    if name == 'slime_jump':
        gain *= .45
    return round(base * gain)


_sounds = {}
_last_play = {}
_failed = set()


def play_sfx(name, x=None, y=None):
    if not SFX_ENABLED or name not in _FILES or name in _failed:
        return
    volume = _volume_for(name, x, y)
    if volume <= 0:
        return
    now = monotonic()
    if now - _last_play.get(name, float('-inf')) < (SLIME_JUMP_INTERVAL if name == "slime_jump" else _MIN_INTERVAL.get(name, 0)):
        return
    try:
        if name not in _sounds:
            from pico2d import load_wav
            sound = load_wav(str(SOUND_DIR / _FILES[name]))
            _sounds[name] = sound
        _sounds[name].set_volume(volume)
        _sounds[name].play()
        _last_play[name] = now
    except Exception as exc:
        # 오디오 장치/파일 문제가 있어도 게임 진행은 유지한다.
        _failed.add(name)
        print(f'[SFX] {name}: {exc}')


def release_sfx():
    global _listener
    _listener = None
    _sounds.clear()
    _last_play.clear()
    _failed.clear()
