from background_music import sync_bgm, release_bgm, handle_bgm_event, draw_bgm_notice
from sound_effects import set_listener
from sound_effects import play_sfx
from pico2d import (
    open_canvas,
    close_canvas,
    clear_canvas,
    update_canvas,
    get_events,
    get_time,
    delay,
    load_image,
    SDL_QUIT,
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDLK_ESCAPE,
    SDLK_RETURN,
    SDLK_F6,
    SDLK_F7,
    SDLK_UP,
    SDLK_e,
)

import main as original_game

from camera import Camera
from hud import (
    draw_player_status,
    draw_skill_bar,
    draw_messages,
    draw_level_effect,
    draw_skill_window,
)
from minimap import Minimap
from player import Player
from portal import Portal
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, GROUND_Y
from stage import Stage, Platform, IMAGE_DIR
from stage2 import DeepForestStage
from stage3 import CaveStage
from ui_theme import panel, text, GOLD, WHITE


# True로 바꾸면 테스트 중에 F6으로 지역을 건너뛸 수 있다.
DEBUG_STAGE_SKIP = False

# F7: 현재 전투 지역의 모든 몬스터를 정상 데미지 경로로 처치한다.
DEBUG_KILL_ALL = True

VILLAGE_IMAGE_PATH = IMAGE_DIR / "village_sprites.png"
DIALOGUE_IMAGE_PATH = IMAGE_DIR / "village_dialogue.png"

ATLAS_WIDTH = 1254
ATLAS_HEIGHT = 1254

# pico2d 왼쪽 아래 기준 (x, y, 너비, 높이)
VILLAGE_SPRITES = {
    "red_house": (55, 676, 519, 499),
    "green_house": (676, 675, 529, 508),
    "straw_house": (26, 46, 575, 518),
    "elder": (725, 36, 398, 551),
}

# (이미지 이름, 월드 x 위치, 화면에 그릴 높이)
# 필드와 미니맵이 같은 배치 정보를 사용한다.
HOUSES = (
    ("red_house", 190, 216),
    ("green_house", 477, 204),
    ("straw_house", 878, 237),
)

QUESTS = {
    1: {
        "title": "초원 길을 열어 줘",
        "destination": "슬라임 지대",
        "lines": (
            "마을 밖 풀밭에 슬라임이 잔뜩 모였단다.",
            "아이들이 다시 다닐 수 있게 슬라임을 모두 물리쳐 주겠니?",
        ),
        "departure": "첫 번째 의뢰 · 초원의 슬라임을 모두 처치하세요.",
    },
    2: {
        "title": "깊은 숲의 늑대 떼",
        "destination": "깊은 숲",
        "lines": (
            "덕분에 아이들이 다시 풀밭에서 놀 수 있게 됐단다.",
            "이번엔 나무꾼들이 돌아올 수 있게 숲길의 늑대 떼를 부탁하마.",
        ),
        "departure": "두 번째 의뢰 · 깊은 숲의 늑대 떼를 처치하세요.",
    },
    3: {
        "title": "동굴에서 들리는 소리",
        "destination": "골렘 동굴",
        "lines": (
            "숲길을 열어 줘서 고맙구나. 그런데 밤마다 땅이 울리는구나.",
            "숲 너머 동굴로 가서 안쪽의 골렘을 쓰러뜨려 주겠니?",
        ),
        "departure": "마지막 의뢰 · 동굴 안쪽의 골렘을 쓰러뜨리세요.",
    },
}

FIRST_CONVERSATION = (
    ("마을 촌장", "여행자구나. 혹시 마을로 오는 길에 슬라임을 보았니?"),
    ("검사", "네. 풀밭에 꽤 많이 모여 있던데요. 무슨 일인가요?"),
    ("마을 촌장", "아이들이 놀던 곳인데, 요 며칠은 아무도 나가질 못한단다."),
    ("검사", "제가 다녀올게요. 아이들이 다시 놀 수 있게 길을 열어 둘게요."),
    ("마을 촌장", "고맙구나. 오른쪽 포탈을 지나면 바로 그 풀밭이란다."),
)

# 각 의뢰를 수락하기 전에 재생하는 스토리 컷신.
QUEST_CONVERSATIONS = {
    1: FIRST_CONVERSATION,
    2: (
        ("마을 촌장", "덕분에 아이들이 다시 풀밭에서 놀 수 있게 됐단다."),
        ("검사", "다행이네요. 이제 마을도 조금은 안전해졌겠죠?"),
        ("마을 촌장", "그런데 깊은 숲에 늑대 떼가 나타났다는 소식이 왔단다."),
        ("검사", "늑대 떼라면 나무꾼들도 숲에 들어가기 어렵겠군요."),
        ("마을 촌장", "그래. 숲길을 지키는 늑대들을 모두 물리쳐 주겠니?"),
        ("검사", "알겠습니다. 이번에도 제가 다녀오겠습니다."),
        ("마을 촌장", "새로 받은 숲의 장검을 챙기렴. 오른쪽 포탈로 가면 된단다."),
    ),
    3: (
        ("마을 촌장", "덕분에 나무꾼들이 무사히 돌아왔단다. 정말 고맙구나."),
        ("검사", "이제 숲길도 안전합니다. 그런데 무슨 걱정이 있으신가요?"),
        ("마을 촌장", "요 며칠 밤마다 숲 너머 동굴에서 땅이 울리는 소리가 난단다."),
        ("검사", "동굴 안에 무언가 있는 모양이군요."),
        ("마을 촌장", "옛날부터 그곳에는 고대 수정 골렘이 잠들어 있었다고 하지."),
        ("검사", "그 골렘이 깨어난 거라면 제가 막아 보겠습니다."),
        ("마을 촌장", "동굴의 돌 몬스터도 조심하렴. 묵직한 대검을 꼭 챙기거라."),
        ("검사", "걱정 마세요. 반드시 무사히 돌아오겠습니다."),
        ("마을 촌장", "부디 조심하렴. 마을의 평화가 네 손에 달렸구나."),
    ),
}


COMBAT_STAGES = {
    1: Stage,
    2: DeepForestStage,
    3: CaveStage,
}


def load_game_image(path):
    if not path.is_file():
        raise FileNotFoundError(
            f"게임 이미지를 찾지 못했습니다.\n"
            f"파일 이름과 저장 위치를 확인해 주세요.\n{path}"
        )
    return load_image(str(path))


class Village(Stage):
    """시작 마을과 의뢰 사이에 돌아오는 새싹 마을."""

    def __init__(self, quest_number=1, completed_stage=None):
        # 원본 Stage 생성자는 슬라임까지 생성하므로
        # 마을에 필요한 지형과 오브젝트만 준비한다.
        self.number = 0
        self.quest_number = quest_number
        self.quest = QUESTS[quest_number]
        self.conversation = QUEST_CONVERSATIONS[quest_number]

        self.accepted = False
        self.next_stage_requested = False
        # 직전 던전에서 확정된 보상만 마을로 전달한다.
        self.pending_rewards = {}
        self.pending_reward_labels = ()
        self.completed_quest = None
        self.reward_received = False
        if (completed_stage is not None and completed_stage.cleared
                and not completed_stage.reward_granted):
            self.pending_rewards = dict(completed_stage.rewards)
            self.pending_reward_labels = tuple(completed_stage.reward_labels)
            self.completed_quest = QUESTS[completed_stage.number]
        self.elder_e_down = False

        self.width = SCREEN_WIDTH
        self.height = SCREEN_HEIGHT

        self.elder_x = 648
        self.spawn_x = 210 if quest_number == 1 else self.elder_x - 74
        self.spawn_y = GROUND_Y

        # 상세 미니맵이 집의 위치와 크기를 읽는 데 사용한다.
        self.village_houses = HOUSES
        self.village_sprites = VILLAGE_SPRITES

        self.platforms = [
            Platform(0, self.width, GROUND_Y, GROUND_Y)
        ]
        self.monsters = []

        self.background = load_game_image(
            IMAGE_DIR / "village_background.png"
        )
        self.platform_image = load_game_image(
            IMAGE_DIR / "village_ground.png"
        )
        self.sprite_sheet = load_game_image(VILLAGE_IMAGE_PATH)

        self.portal = Portal(self.width - 140, GROUND_Y)

        # None이면 일반 마을 화면, 정수이면 해당 순서의 대화 화면.
        self.dialogue_page = None
        self.dialogue_image = None

        # 키를 길게 눌러도 한 번에 대사가 여러 줄 넘어가지 않게 한다.
        self.dialogue_keys_down = set()

    @property
    def in_dialogue(self):
        return self.dialogue_page is not None

    def near_elder(self, player):
        return (
            player.on_ground
            and abs(player.x - self.elder_x) <= 100
        )

    def report_quest(self, player):
        if not self.pending_rewards or self.reward_received:
            return False
        if not player.inventory.grant_items(self.pending_rewards):
            player.show_notice("가방 공간이 부족합니다. 보상 수령을 다시 시도하세요.")
            return False
        self.reward_received = True
        play_sfx("quest_reward")
        self.pending_rewards.clear()
        player.show_notice("퀘스트 완료! 보상 지급. [E] 촌장에게 다시 말 걸기")
        return True

    def accept_quest(self, player):
        if self.accepted or self.pending_rewards:
            return

        self.accepted = True
        play_sfx("quest_accept")
        self.portal.activate()

        player.show_notice(
            "의뢰 수락 · 오른쪽 포탈로 출발하세요."
        )

    def start_conversation(self, player):
        if self.accepted or self.pending_rewards or self.in_dialogue:
            return
        if self.dialogue_image is None:
            self.dialogue_image = load_game_image(DIALOGUE_IMAGE_PATH)

        self.dialogue_page = 0
        self.dialogue_keys_down = {SDLK_e}

        # 대화를 열기 전에 누르고 있던 방향키나 공격키를 정리한다.
        player.left_pressed = False
        player.right_pressed = False
        player.jump_pressed = False
        player.attack_pressed = False

        player.skill_keys_pressed.clear()
        player.inventory.keys_pressed.clear()
        player.inventory.close()

    def handle_dialogue_event(self, event, player):
        if event.type == SDL_KEYUP:
            self.dialogue_keys_down.discard(event.key)
            if event.key == SDLK_e:
                self.elder_e_down = False

            # 대화 전에 누른 ↑ 키도 포탈에서 정상적으로 해제한다.
            if event.key == SDLK_UP:
                self.portal.handle_event(event, player)
            return

        if event.type != SDL_KEYDOWN:
            return

        if event.key not in (SDLK_e, SDLK_RETURN):
            return

        if event.key in self.dialogue_keys_down:
            return

        if getattr(event, "repeat", False):
            return

        self.dialogue_keys_down.add(event.key)

        if self.dialogue_page + 1 < len(self.conversation):
            self.dialogue_page += 1
        else:
            self.dialogue_page = None
            self.elder_e_down = SDLK_e in self.dialogue_keys_down
            self.dialogue_keys_down.clear()
            self.accept_quest(player)

    def handle_portal_event(self, event, player):
        if event.type == SDL_KEYUP and event.key == SDLK_e:
            self.elder_e_down = False
            return

        if event.type == SDL_KEYDOWN and event.key == SDLK_e:
            if getattr(event, "repeat", False) or self.elder_e_down:
                return
            self.elder_e_down = True

            if not self.near_elder(player) or self.accepted:
                return

            if self.pending_rewards:
                self.report_quest(player)
                return

            self.start_conversation(player)

            return

        if self.portal.handle_event(event, player):
            self.next_stage_requested = True
            return

        if (
            event.type == SDL_KEYDOWN
            and event.key == SDLK_UP
            and self.portal.nearby(player)
            and not self.accepted
        ):
            player.show_notice(
                "먼저 촌장에게 완료 보고를 해 주세요." if self.pending_rewards
                else "먼저 마을 가운데 촌장에게 의뢰를 받아 주세요."
            )

    def resolve_clear(self, player):
        # 몬스터가 없는 마을에 전투 지역 클리어 처리를 적용하지 않는다.
        return False

    def update(self, dt, player=None):
        self.portal.update(dt)

    def draw_sprite(self, sprite_name, screen_x, display_height):
        left, bottom, width, height = self.village_sprites[sprite_name]

        scale_x = self.sprite_sheet.w / ATLAS_WIDTH
        scale_y = self.sprite_sheet.h / ATLAS_HEIGHT

        source_left = round(left * scale_x)
        source_bottom = round(bottom * scale_y)
        source_right = round((left + width) * scale_x)
        source_top = round((bottom + height) * scale_y)

        display_width = round(display_height * width / height)

        self.sprite_sheet.clip_draw(
            source_left,
            source_bottom,
            source_right - source_left,
            source_top - source_bottom,
            round(screen_x),
            round(GROUND_Y + display_height / 2),
            display_width,
            display_height,
        )

    def draw(self, camera):
        self.draw_background(camera)

        for sprite_name, world_x, height in self.village_houses:
            self.draw_sprite(
                sprite_name,
                world_x - camera.x,
                height,
            )

        # 마을 바닥은 전체 폭의 전용 흙길 PNG를 한 번만 그린다.
        self.platform_image.draw(
            self.width / 2 - camera.x, GROUND_Y / 2,
            self.width, GROUND_Y,
        )
        self.draw_sprite("elder", self.elder_x - camera.x, 92)
        self.portal.draw(camera)

    def draw_village_ui(self, player, camera, font):
        panel(452, 645, 828, 704, dark=True)
        text(font, 470, 682, "새싹 마을", GOLD)
        shown_quest = self.completed_quest if self.pending_rewards else self.quest
        text(font, 565, 682, shown_quest["title"], WHITE)

        if self.pending_rewards:
            objective = "처치 완료 · 촌장에게 보상을 받으세요."
        elif self.accepted:
            objective = "오른쪽 포탈 → " + self.quest["destination"]
        elif self.reward_received:
            objective = "보상 수령 완료 · 촌장과 다시 대화하세요."
        else:
            objective = "마을 가운데 촌장에게 말을 걸어 보세요."

        text(font, 470, 658, objective, WHITE)

        npc_x = self.elder_x - camera.x
        text(font, npc_x - 35, GROUND_Y + 108, "마을 촌장", WHITE)

        if not self.accepted:
            text(font, npc_x - 3, GROUND_Y + 132,
                 "?" if self.pending_rewards else "!", GOLD)

        if self.near_elder(player):
            self.draw_elder_prompt(font, player)

        elif self.portal.nearby(player):
            panel(385, 208, 895, 254, dark=True)

            if self.accepted:
                message = "[↑] " + self.quest["destination"] + " 입장"
            elif self.pending_rewards:
                message = "촌장에게 완료 보고 후 다음 의뢰를 받으세요."
            else:
                message = "촌장에게 의뢰를 받으면 포탈이 열립니다."

            text(font, 408, 232, message, WHITE)

    def draw_elder_prompt(self, font, player):
        if self.pending_rewards:
            panel(296, 224, 984, 405, dark=True)
            text(font, 320, 380, "마을 촌장 · 퀘스트 완료 보고", GOLD)
            line = ("슬라임을 모두 물리쳤구나! 약속한 보상이란다."
                    if self.quest_number == 2 else
                    "늑대 떼를 물리쳤구나! 약속한 보상을 받으렴.")
            text(font, 320, 352, line, WHITE)
            for index, (item, label) in enumerate(self.pending_reward_labels):
                x = 420 + index * 210
                player.inventory.draw_icon(item, x, 312, 38)
                text(font, x - 55, 278, label, GOLD)
            text(font, 320, 244, "[E] 퀘스트 완료 및 보상 받기", GOLD)
            return

        if self.accepted:
            panel(340, 224, 940, 305, dark=True)
            text(font, 364, 278, "마을 촌장", GOLD)
            text(font, 364, 248, "준비가 되면 오른쪽 포탈로 가 보렴.", WHITE)
            return

        panel(340, 224, 940, 305, dark=True)
        text(font, 364, 278, "마을 촌장", GOLD)
        prompt = ("[E] 마을 촌장에게 말 걸기" if self.quest_number == 1
                  else "[E] 촌장과 대화하기 · 새로운 이야기")
        text(font, 364, 248, prompt, GOLD)

    def draw_conversation(self, camera, font):
        from sdl2 import SDL_SetTextureColorMod

        self.draw_background(camera)

        speaker, line = self.conversation[self.dialogue_page]
        image = self.dialogue_image
        half_width = image.w // 2

        portraits = (
            ("검사", 0, half_width, 285),
            ("마을 촌장", half_width, image.w - half_width, SCREEN_WIDTH - 285),
        )

        portrait_height = 610
        listener_brightness = 80

        try:
            for name, source_x, source_width, center_x in portraits:
                brightness = 255 if name == speaker else listener_brightness

                SDL_SetTextureColorMod(
                    image.texture,
                    brightness,
                    brightness,
                    brightness,
                )

                portrait_width = round(
                    portrait_height * source_width / image.h
                )

                image.clip_draw(
                    source_x,
                    0,
                    source_width,
                    image.h,
                    center_x,
                    95 + portrait_height // 2,
                    portrait_width,
                    portrait_height,
                )
        finally:
            # 두 인물이 한 이미지를 공유하므로 그린 뒤 원래 색으로 복원한다.
            SDL_SetTextureColorMod(image.texture, 255, 255, 255)

        panel(48, 24, SCREEN_WIDTH - 48, 186, dark=True)
        text(font, 82, 154, speaker, GOLD)
        text(font, 82, 105, line, WHITE)

        last_page = self.dialogue_page == len(self.conversation) - 1
        hint = "[E / Enter] 의뢰 수락" if last_page else "[E / Enter] 다음 대사"
        text(font, SCREEN_WIDTH - 280, 51, hint, GOLD)


def draw_village_frame(stage, player, camera, minimap, font):
    clear_canvas()

    if stage.in_dialogue:
        stage.draw_conversation(camera, font)
    else:
        stage.draw(camera)
        player.draw(camera.x)
        player.skills.draw(camera.x)

        draw_level_effect(player, camera.x)
        player.inventory.draw_feedback(camera.x, font)

        draw_player_status(player, stage, font)
        draw_skill_bar(player, font)
        stage.draw_village_ui(player, camera, font)

        minimap.draw(stage, player, camera, font)

        draw_messages(player, font)
        draw_skill_window(player, font)
        player.inventory.draw(font)

    draw_bgm_notice(font)
    update_canvas()


def make_camera(stage, player):
    camera = Camera(stage.width)
    camera.update(player.x, 0.0, snap=True)
    return camera


def start_new_game():
    stage = Village(quest_number=1)
    player = Player(stage)
    return stage, player, make_camera(stage, player)


def change_area(stage, player):
    if stage.number == 0:
        stage_type = COMBAT_STAGES[stage.quest_number]
        next_stage = stage_type()
        if next_stage.number in (1, 2):
            next_stage.defer_rewards = True
        message = stage.quest["departure"]

    elif stage.number in (1, 2):
        next_stage = Village(quest_number=stage.number + 1, completed_stage=stage)
        message = ("마을 귀환 · 촌장에게 완료 보고하고 보상을 받으세요."
                   if next_stage.pending_rewards else
                   "새싹 마을로 돌아왔습니다. 촌장에게 말을 걸어 보세요.")

    else:
        raise ValueError("골렘 동굴은 마지막 지역입니다.")

    # 레벨, 장비, 포션을 보유한 기존 플레이어를 다음 지역으로 옮긴다.
    play_sfx("portal")
    player.enter_stage(next_stage)
    player.show_notice(message)

    return next_stage, make_camera(next_stage, player)


def debug_kill_all(stage, player):
    if stage.number not in (1, 2, 3) or stage.cleared or not player.alive:
        return 0

    killed = 0
    boss = getattr(stage, "boss", None)
    # 보스 사망 시 일반 몬스터도 비활성화되므로 보스는 마지막에 처리한다.
    targets = [monster for monster in stage.monsters if monster is not boss]
    if boss is not None:
        targets.append(boss)

    for monster in targets:
        if not monster.alive:
            continue
        if monster is boss and not boss.active:
            boss.awaken()
        direction = 1 if monster.x >= player.x else -1
        if player.deal_damage(monster, monster.hp, direction) and not monster.alive:
            killed += 1

    if killed:
        stage.resolve_clear(player)
        if not (stage.number == 3 and stage.cleared):
            player.show_notice(f"[DEBUG] 몬스터 {killed}마리 처치 완료")
    return killed


def handle_events(stage, player):
    action = "continue"

    for event in get_events():
        if event.type == SDL_QUIT:
            return "quit"

        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            return "quit"

        if handle_bgm_event(event):
            continue

        if stage.number == 0 and stage.in_dialogue:
            stage.handle_dialogue_event(event, player)
            continue

        if not player.alive:
            if event.type == SDL_KEYDOWN and event.key == SDLK_RETURN:
                return "restart"
            continue

        if (stage.number == 3 and stage.cleared
                and stage.handle_result_event(event, player)):
            if (
                event.type == SDL_KEYDOWN
                and event.key == SDLK_RETURN
                and stage.victory_time >= 2.2
            ):
                return "restart"
            continue

        if (
            DEBUG_KILL_ALL
            and event.type == SDL_KEYDOWN
            and event.key == SDLK_F7
            and not getattr(event, "repeat", False)
        ):
            debug_kill_all(stage, player)
            continue

        if (
            DEBUG_STAGE_SKIP
            and event.type == SDL_KEYDOWN
            and event.key == SDLK_F6
            and not getattr(event, "repeat", False)
            and stage.number < 3
        ):
            action = "change_area"
            continue

        stage.handle_portal_event(event, player)

        # 방금 대화를 연 E 입력을 일반 플레이 입력에 넘기지 않는다.
        if stage.number == 0 and stage.in_dialogue:
            continue

        player.handle_event(event)

    if stage.number < 3 and stage.next_stage_requested:
        action = "change_area"

    return action


def main():
    open_canvas(SCREEN_WIDTH, SCREEN_HEIGHT)

    try:
        normal_font, title_font = original_game.load_ui_fonts()
        minimap = Minimap()

        stage, player, camera = start_new_game()
        previous_time = get_time()

        while True:
            current_time = get_time()
            frame_time = max(0.0, min(current_time - previous_time, 0.1))
            previous_time = current_time

            set_listener(player.x, player.y)
            player.skills.camera_x = camera.x
            action = handle_events(stage, player)

            if action == "quit":
                break

            if action == "restart":
                stage, player, camera = start_new_game()
                previous_time = get_time()
                frame_time = 0.0

            elif action == "change_area":
                stage, camera = change_area(stage, player)
                previous_time = get_time()
                frame_time = 0.0

            set_listener(player.x, player.y)
            # 대화 중에는 필드의 이동, 공격, 스킬 시간이 멈춘다.
            dialogue_open = stage.number == 0 and stage.in_dialogue

            if not dialogue_open:
                original_game.update(stage, player, frame_time)

                if player.alive:
                    if (stage.number == 3 and stage.arena_started
                            and not (stage.cleared and not stage.result_visible)):
                        camera.x = stage.arena_left
                    else:
                        camera.update(player.x, frame_time)

            if stage.number == 0:
                draw_village_frame(
                    stage,
                    player,
                    camera,
                    minimap,
                    normal_font,
                )
            else:
                original_game.draw(
                    stage,
                    player,
                    camera,
                    minimap,
                    normal_font,
                    title_font,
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
    main()