"""지역별 BGM 관리. 효과음과 별도로 동작한다."""
from pathlib import Path

BGM_DIR = Path(__file__).resolve().parent / 'assets' / 'bgm'
BGM_ENABLED = True
BGM_VOLUME = 32  # 0~128
BGM_FILES = {
    0: 'village_henesys',
    1: 'stage1_training_forest',
    2: 'stage2_ellin_forest',
    3: 'stage3_cave_of_life',
    'final_boss': 'boss_horntail',
    'ending': 'ending_dimension_library',
}

_current_stage = None
_music = None
_failed = set()


def stop_bgm():
    global _music, _current_stage
    if _music is not None:
        try:
            stop = getattr(_music, 'stop', None)
            if callable(stop):
                stop()
            else:
                from sdl2.sdlmixer import Mix_HaltMusic
                Mix_HaltMusic()
        except Exception as exc:
            print(f'[BGM] stop: {exc}')
    _music = None
    _current_stage = None


def sync_bgm(stage_number, player_alive=True, boss_battle=False, stage_cleared=False):
    global _music, _current_stage
    target = stage_number
    if stage_number == 3:
        if stage_cleared:
            target = 'ending'
        elif boss_battle:
            target = 'final_boss'
    if not BGM_ENABLED or not player_alive or target not in BGM_FILES:
        target = None
    if target == _current_stage:
        return
    stop_bgm()
    if target is None or target in _failed:
        return
    stem = BGM_FILES[target]
    path = next((BGM_DIR / (stem + ext) for ext in ('.ogg', '.mp3', '.wav')
                 if (BGM_DIR / (stem + ext)).is_file()), None)
    if path is None:
        print(f'[BGM] 음원 없음: {BGM_DIR / stem} (.ogg/.mp3/.wav)')
        _failed.add(target)
        return
    try:
        from pico2d import load_music
        _music = load_music(str(path))
        _music.set_volume(max(0, min(128, BGM_VOLUME)))
        _music.repeat_play()
        _current_stage = target
    except Exception as exc:
        stop_bgm()
        _failed.add(target)
        print(f'[BGM] {path.name}: {exc}')


def release_bgm():
    stop_bgm()
    _failed.clear()
