// Edit only Cinema's 48 kHz, 160 kbps MPEG-1 stereo master and PCM click.
// Always work from the unchanged original, so restoring 20 is bit exact.
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static bool music_frame(uint8_t *p, int steps) {
    // MPEG-1 Layer III, no CRC, no padding, stereo or joint stereo.
    if (p[0] != 255 || p[1] != 251 || (p[2] & 254) != 164 || (p[3] >> 6) > 1)
        return false;
    // Side info: 9 reservoir bits, 3 private, 8 scfsi, then 4 x 59 bits.
    // global_gain follows part2_3_length and big_values in each channel.
    for (int i = 0; i < 4; i++) {
        int bit = 32 + 20 + i * 59 + 12 + 9, off = bit / 8, shift = 8 - bit % 8;
        unsigned pair = (p[off] << 8) | p[off + 1];
        int value = (pair >> shift) & 255;
        value = value > steps ? value - steps : 0;
        pair = (pair & ~(255u << shift)) | ((unsigned)value << shift);
        p[off] = pair >> 8;
        p[off + 1] = pair;
    }
    return true;
}

static bool music_copy(FILE *src, FILE *out, int level) {
    uint8_t buf[480 * 32];
    if (fread(buf, 1, 10, src) != 10 || memcmp(buf, "ID3", 3) != 0)
        return false;
    unsigned tag = 0;
    for (int i = 6; i < 10; i++) {
        if (buf[i] & 128)
            return false;
        tag = tag * 128 + buf[i];
    }
    if (tag > sizeof(buf) - 10 || fread(buf + 10, 1, tag, src) != tag ||
        fwrite(buf, 1, tag + 10, out) != tag + 10)
        return false;
    size_t n, frames = 0;
    while ((n = fread(buf, 1, sizeof(buf), src))) {
        if (n % 480)
            return false;
        for (size_t i = 0; i < n; i += 480) {
            if (!music_frame(buf + i, 20 - level))
                return false;
            frames++;
        }
        if (fwrite(buf, 1, n, out) != n)
            return false;
    }
    return frames > 1 && feof(src);
}

static bool click_copy(FILE *src, FILE *out, int level) {
    uint8_t buf[8192];
    size_t n = fread(buf, 1, sizeof(buf), src);
    if (n < 44 || n == sizeof(buf) || memcmp(buf, "RIFF", 4) || memcmp(buf + 8, "WAVEfmt ", 8) ||
        buf[20] != 1 || buf[22] != 1 || buf[34] != 16)
        return false;
    for (size_t i = 12; i + 8 <= n;) {
        uint32_t len;
        memcpy(&len, buf + i + 4, 4);
        if (len > n - i - 8)
            return false;
        if (!memcmp(buf + i, "data", 4)) {
            if (!len || (len & 1))
                return false;
            for (size_t j = i + 8; j < i + 8 + len; j += 2) {
                int16_t sample;
                memcpy(&sample, buf + j, 2);
                sample = (int)sample * level / 20;
                memcpy(buf + j, &sample, 2);
            }
            return fwrite(buf, 1, n, out) == n;
        }
        i += 8 + len + (len & 1);
    }
    return false;
}

static bool render_gain(const char *from, const char *to, int level, bool music) {
    if (level < 0 || level > 20 || (music && !level))
        return false;
    FILE *src = fopen(from, "rb");
    if (!src)
        return false;
    FILE *out = fopen(to, "wb");
    bool ok = out && (music ? music_copy(src, out, level) : click_copy(src, out, level));
    if (ferror(src))
        ok = false;
    fclose(src);
    if (out) {
        if (fflush(out) || fsync(fileno(out)))
            ok = false;
        if (fclose(out))
            ok = false;
        if (!ok)
            unlink(to);
    }
    return ok;
}
