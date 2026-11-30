from background_music import sync_bgm, release_bgm, handle_bgm_event, draw_bgm_notice
from sound_effects import set_listener
import os
from pathlib import Path

from pico2d import (
    open_canvas,
    close_canvas,
    clear_canvas,
    update_canvas,
    get_events,
    get_time,
    delay,
    load_font,
    draw_rectangle,
    SDL_QUIT,
    SDL_KEYDOWN,
    SDLK_ESCAPE,
    SDLK_RETURN,
    SDLK_F6,
)

from settings import SCREEN_WIDTH, SCREEN_HEIGHT
from player import Player
from stage import Stage
from camera import Camera
from ui_theme import panel
from minimap import Minimap
from hud import (
    draw_player_status,
    draw_skill_bar,
    draw_messages,
    draw_level_effect,
    draw_stage_header,
    draw_skill_window,
)


# 테스트용 스테이지 스킵.
# False로 바꾸면 F6 스킵 기능을 사용하지 않는다.
DEBUG_STAGE_SKIP = True


def load_ui_fonts():
    windows_directory = Path(
        os.environ.get("WINDIR", r"C:\Windows")
    )

    font_path = windows_directory / "Fonts" / "malgun.ttf"

    if not font_path.is_file():
        raise FileNotFoundError(
            f"한글 표시용 글꼴을 찾지 못했습니다: {font_path}"
        )

    normal_font = load_font(str(font_path), 16)
    title_font = load_font(str(font_path), 38)

    return normal_font, title_font


def handle_events(player):
    action = "continue"

    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"

        if (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_ESCAPE
        ):
            return "quit"

        if handle_bgm_event(event):
            continue

        # 테스트용 F6 스테이지 이동.
        if (
            DEBUG_STAGE_SKIP
            and event.type == SDL_KEYDOWN
            and event.key == SDLK_F6
        ):
            # 키를 길게 눌렀을 때 여러 스테이지를 건너뛰지 않는다.
            if getattr(event, "repeat", 0):
                continue

            if player.alive:
                if player.stage.number < 3:
                    action = "skip_stage"
                else:
                    player.show_notice(
                        "현재 마지막 스테이지입니다."
                    )

            continue

        if player.stage.number == 3 and player.stage.cleared:
            if player.stage.handle_result_event(event, player):
                if (event.type == SDL_KEYDOWN and event.key == SDLK_RETURN
                        and player.stage.victory_time >= 2.2):
                    action = "restart"
                continue

        if (
            not player.alive
            or (
                player.stage.number == 3
                and player.stage.cleared
                and player.stage.result_visible
            )
        ):
            if (
                event.type == SDL_KEYDOWN
                and event.key == SDLK_RETURN
            ):
                if (
                    not player.alive
                    or player.stage.victory_time >= 2.2
                ):
                    action = "restart"

        else:
            player.stage.handle_portal_event(event, player)
            player.handle_event(event)

    return action


def update(stage, player, frame_time):
    # 게임 오버 상태에서는 몬스터를 포함해 진행을 멈춘다.
    if not player.alive:
        return

    remaining_time = frame_time
    max_step = 1.0 / 120.0

    while remaining_time > 0:
        step = min(remaining_time, max_step)
        set_listener(player.x, player.y)

        if stage.number == 3 and stage.cleared:
            stage.resolve_clear(player)
            if stage.result_visible:
                stage.update(remaining_time, player)
                return
            stage.update(step, player)
            player.update(step)
            remaining_time -= step
            continue

        stage.update(step, player)
        player.update(step)

        if stage.number == 3:
            stage.constrain_player(player)

        # 공격 판정이 끝난 뒤 처치된 몬스터를 제거한다.
        stage.monsters[:] = [
            monster
            for monster in stage.monsters
            if monster.alive
        ]

        if not player.alive:
            break

        stage.resolve_clear(player)
        remaining_time -= step


def advance_stage(stage, player):
    if stage.number == 1:
        from stage2 import DeepForestStage
        next_stage = DeepForestStage()

    elif stage.number == 2:
        from stage3 import CaveStage
        next_stage = CaveStage()

    else:
        raise ValueError(
            "마지막 스테이지 이후의 지역은 없습니다."
        )

    # 레벨·능력치·소지품을 유지하고
    # 이전 맵의 공격과 이동 상태를 정리한다.
    from sound_effects import play_sfx
    play_sfx("portal")
    player.enter_stage(next_stage)

    camera = Camera(next_stage.width)
    camera.update(player.x, 0, snap=True)

    return next_stage, camera


def draw_game_over(normal_font, title_font):
    center_x = SCREEN_WIDTH / 2
    center_y = SCREEN_HEIGHT / 2

    panel(
        center_x - 240,
        center_y - 105,
        center_x + 240,
        center_y + 105,
        dark=True
    )

    title_font.draw(
        center_x - 90,
        center_y + 40,
        "게임 오버",
        (255, 220, 160)
    )

    normal_font.draw(
        center_x - 110,
        center_y - 15,
        "Enter : 처음부터 다시 시작",
        (255, 255, 255)
    )

    normal_font.draw(
        center_x - 65,
        center_y - 55,
        "ESC : 게임 종료",
        (210, 210, 210)
    )


def draw(
    stage,
    player,
    camera,
    minimap,
    normal_font,
    title_font
):
    clear_canvas()

    stage.draw(camera)
    player.draw(camera.x)
    player.skills.draw(camera.x)

    draw_level_effect(player, camera.x)
    player.inventory.draw_feedback(
        camera.x,
        normal_font
    )

    # 몬스터 체력바.
    for monster in stage.monsters:
        if camera.visible(
            monster.x - monster.width,
            monster.x + monster.width
        ):
            monster.draw_health_bar(camera.x)

    draw_player_status(player, stage, normal_font)
    draw_skill_bar(player, normal_font)
    draw_messages(player, normal_font)
    draw_stage_header(stage, player, normal_font)

    minimap.draw(
        stage,
        player,
        camera,
        normal_font
    )

    stage.draw_status(
        player,
        normal_font,
        title_font
    )

    draw_skill_window(player, normal_font)
    player.inventory.draw(normal_font)

    if not player.alive:
        draw_game_over(normal_font, title_font)

    draw_bgm_notice(normal_font)
    update_canvas()


def main():
    open_canvas(SCREEN_WIDTH, SCREEN_HEIGHT)

    try:
        normal_font, title_font = load_ui_fonts()

        stage = Stage()
        player = Player(stage)

        camera = Camera(stage.width)
        camera.update(player.x, 0.0, snap=True)

        minimap = Minimap()
        previous_time = get_time()

        while True:
            current_time = get_time()
            frame_time = current_time - previous_time
            previous_time = current_time

            frame_time = max(
                0.0,
                min(frame_time, 0.1)
            )

            set_listener(player.x, player.y)
            player.skills.camera_x = camera.x
            action = handle_events(player)

            if action == "quit":
                break

            if action == "restart":
                # 맵과 몬스터, 플레이어를 새로 생성한다.
                stage = Stage()
                player = Player(stage)

                camera = Camera(stage.width)
                camera.update(
                    player.x,
                    0.0,
                    snap=True
                )

                # 로딩 시간을 게임 시간에 포함하지 않는다.
                previous_time = get_time()
                frame_time = 0.0

            # 정상 포탈 이동과 F6 이동을 같은 함수로 처리한다.
            # 두 조건이 동시에 성립해도 한 번만 이동한다.
            if (
                player.alive
                and stage.number < 3
                and (
                    action == "skip_stage"
                    or stage.next_stage_requested
                )
            ):
                stage, camera = advance_stage(
                    stage,
                    player
                )

                previous_time = get_time()
                frame_time = 0.0

            set_listener(player.x, player.y)
            update(stage, player, frame_time)


            if player.alive:
                if (
                    stage.number == 3
                    and stage.arena_started
                    and not (stage.cleared and not stage.result_visible)
                ):
                    camera.x = stage.arena_left

                else:
                    camera.update(
                        player.x,
                        frame_time
                    )

            draw(
                stage,
                player,
                camera,
                minimap,
                normal_font,
                title_font
            )

            sync_bgm(
                stage.number,
                player.alive,
                boss_battle=(stage.number == 3 and stage.arena_started),
                stage_cleared=(stage.number == 3 and stage.cleared),
            )
            delay(0.01)

    finally:
        from sound_effects import release_sfx

        release_bgm()
        release_sfx()
        close_canvas()


if __name__ == "__main__":
    from village_main import main as start_village_game
    start_village_game()