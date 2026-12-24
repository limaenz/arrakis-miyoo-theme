// Arrakis Cinema companion for the Miyoo Mini Plus (SDL 1.2).
#include "gain.h"
#include <SDL.h>
#include <SDL_image.h>
#include <SDL_ttf.h>
#include <math.h>

#define THEME "/mnt/SDCARD/Themes/Arrakis Cinema by limaenz/"
extern int Mix_OpenAudio(int, Uint16, int, int);
extern void Mix_CloseAudio(void);
extern void *Mix_LoadMUS(const char *);
extern void *Mix_LoadWAV_RW(SDL_RWops *, int);
extern int Mix_PlayMusic(void *, int), Mix_PlayChannelTimed(int, void *, int, int);
extern int Mix_VolumeMusic(int), Mix_Volume(int, int);
extern void Mix_FreeMusic(void *), Mix_FreeChunk(void *);
extern int Mix_HaltMusic(void), Mix_HaltChannel(int);

static SDL_Surface *display, *canvas, *background, *focus;
static TTF_Font *title, *label, *small, *hint;
static void *score, *tick;
static int value[4], original[4], last[3], row = 1;
static const int gold = 0xd5bc94, ivory = 0xf4eee5, muted = 0xbcb3a5;
static const char *labels[] = {"Menu sound", "Music", "Navigation click", "Carousel"};
static const char *modes[] = {"Instant", "Quick", "Smooth"};
static const char *help[] = {
    "Overall menu level. Game volume stays unchanged.", "Adjust the score independently of navigation.",
    "Use left or right to audition the click.", "Instant skips slides. Quick keeps a short slide."};

static void rect(int x, int y, int w, int h, int rgb) {
    SDL_Rect dst = {x, y, w, h};
    SDL_FillRect(canvas, &dst, SDL_MapRGB(canvas->format, rgb >> 16, rgb >> 8, rgb));
}
static void text(TTF_Font *font, const char *s, int x, int y, int rgb) {
    SDL_Color c = {rgb >> 16, rgb >> 8, rgb, 0};
    SDL_Surface *line = TTF_RenderUTF8_Blended(font, s, c);
    if (!line)
        return;
    SDL_Rect to = {x < 0 ? -x - line->w : x, y - line->h / 2, 0, 0};
    SDL_BlitSurface(line, NULL, canvas, &to);
    SDL_FreeSurface(line);
}
static void paint(const char *message) {
    static int previous = -1, shown[4];
    bool partial = previous == row && !message;
    for (int i = 0; i < 4; i++)
        if (i != row && shown[i] != value[i])
            partial = false;
    memcpy(shown, value, sizeof shown);
    previous = message ? -1 : row;
    SDL_Rect band = {0, 74 + 72 * row, 640, 72};
    if (partial)
        SDL_SetClipRect(canvas, &band);
    SDL_BlitSurface(background, NULL, canvas, NULL);
    if (!partial) {
        rect(0, 0, 640, 59, 0x10100f);
        rect(0, 59, 640, 1, 0x41392f);
        text(title, "ARRAKIS", 26, 30, gold);
        text(title, "MIXER", -614, 30, ivory);
    }
    for (int i = 0; i < 4; i++) {
        if (partial && i != row)
            continue;
        int y = 110 + 72 * i;
        if (i == row) {
            SDL_Rect r = {0, y - focus->h / 2, 0, 0};
            SDL_BlitSurface(focus, NULL, canvas, &r);
        }
        text(label, labels[i], 30, y, i == row ? ivory : muted);
        if (i < 3) {
            for (int k = 0; k < 20; k++)
                rect(256 + 13 * k, y - 7, 10, 14, k < value[i] ? (i == row ? gold : muted) : 0x463e35);
            char level[16] = "Off";
            if (value[i])
                snprintf(level, sizeof level, "%d/20", value[i]);
            text(label, level, -610, y, i == row ? gold : ivory);
        } else
            text(label, modes[value[i]], -610, y, i == row ? gold : ivory);
    }
    if (!partial) {
        text(small, message ? message : help[row], 30, 390, message ? gold : muted);
        rect(0, 420, 640, 60, 0x10100f);
        rect(0, 420, 640, 1, 0x41392f);
        const char *keys[] = {"A", "B", "X", "Y"}, *names[] = {"SAVE", "BACK", "MUTE", "RESET"};
        for (int i = 0; i < 4; i++) {
            int x = 37 + 153 * i;
            int color = i == 0 ? gold : muted;
            for (int dy = -14; dy <= 14; dy++)
                for (int dx = -14; dx <= 14; dx++) {
                    double coverage = 1.0 - fabs(sqrt(dx * dx + dy * dy) - 13.3);
                    if (coverage <= 0)
                        continue;
                    int r = 16 + coverage * ((color >> 16) - 16);
                    int g = 16 + coverage * (((color >> 8) & 255) - 16);
                    int b = 15 + coverage * ((color & 255) - 15);
                    rect(x + dx, 450 + dy, 1, 1, (r << 16) | (g << 8) | b);
                }
            int w;
            TTF_SizeUTF8(hint, keys[i], &w, NULL);
            text(hint, keys[i], x - w / 2, 451, color);
            text(hint, (i == 2 && row == 3) ? "SKIP" : names[i], x + 23, 451, muted);
        }
    }
    SDL_SetClipRect(canvas, NULL);
    int start = partial ? band.y : 0, end = partial ? band.y + band.h : 480;
    // Device SDL presents upside down, with a possibly padded pitch.
    if (SDL_LockSurface(display))
        return;
    for (int y = start; y < end; y++) {
        Uint32 *src = (Uint32 *)((Uint8 *)canvas->pixels + y * canvas->pitch);
        Uint32 *dst = (Uint32 *)((Uint8 *)display->pixels + (479 - y) * display->pitch);
        for (int x = 0; x < 640; x++)
            dst[639 - x] = src[x];
    }
    SDL_UnlockSurface(display);
    if (partial)
        SDL_UpdateRect(display, 0, 480 - end, 640, end - start);
    else
        SDL_Flip(display);
}
static void preview(void) {
    int master = value[0] * 128 / 20;
    int music = value[1] ? lround(master * exp2((value[1] - 20) / 4.0)) : 0;
    Mix_VolumeMusic(music);
    Mix_Volume(-1, master * value[2] / 20);
    if (tick)
        Mix_PlayChannelTimed(0, tick, 0, -1);
}
static bool save(void) {
    if (!memcmp(value, original, sizeof value))
        return true;
    paint("Saving mix...");
    if (value[1] != original[1] && value[1] && !render_gain("master.mp3", "music.next", value[1], true))
        return false;
    if (value[2] != original[2] && !render_gain("master.wav", "click.next", value[2], false))
        return false;
    char cmd[160];
    snprintf(cmd, sizeof cmd, "sh ./save.sh %d %d %d %d %d %d %d %d", value[0], value[1], value[2],
             value[3], original[0], original[1], original[2], original[3]);
    return system(cmd) == 0;
}
int main(int argc, char **argv) {
    if (argc != 5)
        return 1;
    for (int i = 0; i < 4; i++) {
        char *end;
        long n = strtol(argv[i + 1], &end, 10);
        if (end == argv[i + 1] || *end || n < 0 || n > (i == 3 ? 2 : 20))
            return 1;
        original[i] = value[i] = n;
        if (i < 3)
            last[i] = n ? n : 20;
    }
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO | SDL_INIT_TIMER) || TTF_Init())
        return 2;
    display = SDL_SetVideoMode(640, 480, 32, SDL_SWSURFACE);
    if (!display || display->w != 640 || display->h != 480 || display->format->BytesPerPixel != 4)
        return 3;
    SDL_ShowCursor(SDL_DISABLE);
    SDL_EnableKeyRepeat(325, 95);
    SDL_PixelFormat *fmt = display->format;
    canvas = SDL_CreateRGBSurface(0, 640, 480, 32, fmt->Rmask, fmt->Gmask, fmt->Bmask, 0);
    title = TTF_OpenFont(THEME "ArrakisDisplay.ttf", 24);
    label = TTF_OpenFont(THEME "ArrakisText.ttf", 26);
    small = TTF_OpenFont(THEME "ArrakisText.ttf", 20);
    hint = TTF_OpenFont(THEME "ArrakisDisplay.ttf", 18);
    background = IMG_Load(THEME "skin/background.png");
    focus = IMG_Load(THEME "skin/bg-list-s.png");
    if (!canvas || !background || !focus || !title || !label || !small || !hint)
        return 4;
    SDL_Surface *native = SDL_DisplayFormat(background);
    if (native) {
        SDL_FreeSurface(background);
        background = native;
    }
    bool sound = Mix_OpenAudio(48000, AUDIO_S16SYS, 2, 1024) == 0;
    if (sound) {
        score = Mix_LoadMUS("master.mp3");
        SDL_RWops *file = SDL_RWFromFile("master.wav", "rb");
        tick = file ? Mix_LoadWAV_RW(file, 1) : NULL;
        preview();
        if (score)
            Mix_PlayMusic(score, -1);
    }
    paint(score && tick ? NULL : "Audio preview unavailable");
    SDL_Event event;
    bool held = false;
    while (SDL_WaitEvent(&event)) {
        if (event.type == SDL_QUIT)
            break;
        if (event.type == SDL_KEYUP &&
            (event.key.keysym.sym == SDLK_LSHIFT || event.key.keysym.sym == SDLK_LALT))
            held = false;
        if (event.type != SDL_KEYDOWN)
            continue;
        SDLKey key = event.key.keysym.sym;
        if (key == SDLK_LSHIFT || key == SDLK_LALT) {
            if (held)
                continue;
            held = true;
        }
        if (key == SDLK_LCTRL || key == SDLK_ESCAPE)
            break;
        if (key == SDLK_SPACE) {
            if (save())
                break;
            paint("Save failed. Press B to go back.");
            continue;
        }
        if (key == SDLK_UP || key == SDLK_DOWN)
            row = (row + (key == SDLK_UP ? 3 : 1)) % 4;
        else if (key == SDLK_LEFT || key == SDLK_RIGHT) {
            int v = value[row] + (key == SDLK_LEFT ? -1 : 1);
            if (v < 0 || v > (row == 3 ? 2 : 20))
                continue;
            value[row] = v;
        } else if (key == SDLK_LSHIFT)
            value[row] = value[row] ? 0 : (row == 3 ? 1 : last[row]);
        else if (key == SDLK_LALT) {
            value[0] = original[0];
            value[1] = value[2] = 20;
            value[3] = 1;
            last[1] = last[2] = 20;
        } else
            continue;
        if (row < 3 && value[row])
            last[row] = value[row];
        if (sound)
            preview();
        paint(NULL);
    }
    if (sound) {
        Mix_HaltMusic();
        Mix_HaltChannel(-1);
        if (score)
            Mix_FreeMusic(score);
        if (tick)
            Mix_FreeChunk(tick);
        Mix_CloseAudio();
    }
    SDL_FreeSurface(canvas);
    SDL_FreeSurface(background);
    SDL_FreeSurface(focus);
    TTF_CloseFont(title);
    TTF_CloseFont(label);
    TTF_CloseFont(small);
    TTF_CloseFont(hint);
    TTF_Quit();
    SDL_Quit();
    return 0;
}
