
# -*- coding: utf-8 -*-
"""GLSL shader kaynaklari (aydınlatma ve post-process)."""

VS_LIT = """#version 330

in vec3 vertexPosition;
in vec2 vertexTexCoord;
in vec3 vertexNormal;
in vec4 vertexColor;

uniform mat4 mvp;
uniform mat4 matModel;
uniform mat4 matNormal;

out vec3 fragPosition;
out vec3 fragNormal;
out vec3 fragLocal;
out vec4 fragColor;

void main()
{
    vec4 worldPosition = matModel * vec4(vertexPosition, 1.0);

    fragPosition = worldPosition.xyz;
    fragNormal = normalize(mat3(matNormal) * vertexNormal);
    fragLocal = matModel[3].xyz + vertexPosition;
    fragColor = vertexColor;

    gl_Position = mvp * vec4(vertexPosition, 1.0);
}
"""

FS_LIT = """#version 330

in vec3 fragPosition;
in vec3 fragNormal;
in vec3 fragLocal;
in vec4 fragColor;

uniform vec4 colDiffuse;
uniform vec3 viewPos;
uniform float pattern;
uniform float vm;
uniform float skinMode;
uniform vec3 skinA;
uniform vec3 skinB;
uniform vec3 skinPrimary;
uniform vec3 skinEmission;
uniform float skinSpeed;
uniform float skinStrength;
uniform float time;
uniform float skinBoost;

out vec4 finalColor;

const float PI = 3.14159265;

float hash(vec2 p)
{
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p)
{
    vec2 i = floor(p);
    vec2 f = fract(p);

    f = f * f * (3.0 - 2.0 * f);

    float a = hash(i);
    float b = hash(i + vec2(1.0, 0.0));
    float c = hash(i + vec2(0.0, 1.0));
    float d = hash(i + vec2(1.0, 1.0));

    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p)
{
    float value = 0.0;
    float amplitude = 0.5;

    for (int i = 0; i < 5; i++)
    {
        value += noise(p) * amplitude;
        p *= 2.03;
        amplitude *= 0.5;
    }

    return value;
}

float fresnel(vec3 N, vec3 V)
{
    return pow(1.0 - max(dot(N, V), 0.0), 5.0);
}

void main()
{
    vec3 N = normalize(fragNormal);
    vec3 V = normalize(viewPos - fragPosition);

    vec3 base = colDiffuse.rgb * fragColor.rgb;

    float ao = 1.0;
    float roughness = 0.72;

    // Procedural material.
    if (pattern > 0.5)
    {
        vec2 uv;

        if (abs(N.y) > 0.5)
            uv = fragPosition.xz;
        else if (abs(N.x) > abs(N.z))
            uv = fragPosition.zy;
        else
            uv = fragPosition.xy;

        float largeNoise = fbm(uv * 2.0);
        float mediumNoise = fbm(uv * 9.0);
        float fineNoise = noise(uv * 65.0);

        float detail =
            largeNoise * 0.50 +
            mediumNoise * 0.32 +
            fineNoise * 0.18;

        base *= 0.72 + detail * 0.55;

        // Surface imperfections.
        float pores = noise(uv * 110.0);
        base *= 0.94 + pores * 0.10;

        // Surface grid.
        vec2 grid = abs(fract(uv / 2.0 + 0.5) - 0.5);

        float gridLine = 1.0 - smoothstep(
            0.0,
            0.018,
            min(grid.x, grid.y)
        );

        base *= 1.0 - gridLine * 0.20;

        // Height-based approximation of ambient occlusion.
        float heightAO = smoothstep(
            -0.5,
            2.5,
            fragPosition.y
        );

        ao *= mix(0.58, 1.0, heightAO);

        roughness = 0.88;
    }

    // Python tarafindan secilen prosedurel kaplama (viewmodel).
    if (skinMode > 0.5)
    {
        vec3 lp = fragLocal;
        float lum = dot(base, vec3(0.299, 0.587, 0.114));
        vec3 rec = mix(skinB, skinA, smoothstep(0.06, 0.82, lum));

        if (skinMode < 1.5)
        {
            float stripes = sin(lp.x * 34.0 + lp.y * 9.0 + lp.z * 23.0 + noise(lp.xy * 17.0) * 6.0);
            rec = mix(skinB * 0.52, skinA, smoothstep(-0.30, 0.82, stripes));
            rec = mix(rec, vec3(1.0, 0.86, 0.52), smoothstep(0.62, 1.0, lum) * 0.38);
            roughness = 0.64;
        }
        else if (skinMode < 2.5)
        {
            float vein = abs(sin(lp.x * 27.0 + lp.z * 33.0 + fbm(lp.xy * 10.0) * 7.0));
            rec = mix(skinB, skinA, smoothstep(0.10, 0.96, lum) * 0.64);
            rec += skinA * pow(1.0 - vein, 11.0) * 0.85;
            rec *= 0.84 + 0.20 * noise(lp.xz * 61.0);
            roughness = 0.34;
        }
        else if (skinMode < 3.5)
        {
            vec2 grid = abs(fract(lp.xy * 13.0) - 0.5);
            float line = 1.0 - smoothstep(0.0, 0.055, min(grid.x, grid.y));
            rec = mix(skinB, skinA, line * 0.72 + smoothstep(0.35, 0.95, lum) * 0.35);
            roughness = 0.46;
        }
        else if (skinMode < 4.5)
        {
            float crack = abs(sin(lp.x * 21.0 + lp.z * 29.0 + fbm(lp.yz * 13.0) * 5.0));
            rec = mix(skinB, skinA, pow(1.0 - crack, 9.0) * 0.85);
            rec = mix(rec, vec3(1.0, 0.48, 0.28), smoothstep(0.70, 1.0, lum) * 0.28);
            roughness = 0.52;
        }
        else if (skinMode < 5.5)
        {
            float shard = sin(lp.x * 23.0 + lp.y * 17.0) * cos(lp.z * 19.0 - lp.x * 8.0);
            rec = mix(skinB, skinA, smoothstep(-0.15, 0.85, shard) * 0.68);
            rec = mix(rec, vec3(0.90, 0.98, 1.0), smoothstep(0.72, 1.0, lum) * 0.32);
            roughness = 0.22;
        }
        else if (skinMode < 6.5)
        {
            float crack = abs(sin(lp.x * 19.0 + lp.z * 31.0 + fbm(lp.xy * 15.0) * 6.0));
            rec = mix(skinB, skinA, pow(1.0 - crack, 8.0) * 0.88);
            rec += vec3(0.45, 0.11, 0.02) * pow(1.0 - crack, 15.0);
            roughness = 0.48;
        }
        else if (skinMode < 7.5)
        {
            float band = 0.5 + 0.5 * sin(lp.z * 18.0 + fbm(lp.xy * 6.0) * 8.0 + time * 0.8);
            rec = mix(skinB, skinA, smoothstep(0.15, 0.92, band));
            rec += skinA * pow(band, 10.0) * 0.45;
            roughness = 0.36;
        }
        else if (skinMode < 8.5)
        {
            float stars = step(0.985, hash(floor(lp.xz * 190.0)));
            float neb = fbm(lp.xy * 4.0 + vec2(time * 0.02, 0.0));
            rec = mix(skinB, skinA, smoothstep(0.20, 0.85, neb));
            rec += vec3(0.9, 0.85, 1.0) * stars;
            roughness = 0.30;
        }
        else if (skinMode < 9.5)
        {
            vec2 g = lp.xy * 11.0;
            vec2 cell = floor(g);
            vec2 q = fract(g) - 0.5;
            float hexEdge = 1.0 - smoothstep(0.30, 0.40, max(abs(q.x), abs(q.y)));
            float pulse = 0.5 + 0.5 * sin(time * 2.4 + cell.x * 1.7 + cell.y * 2.3);
            rec = mix(skinB, skinA, hexEdge * (0.5 + 0.5 * pulse));
            rec += skinA * hexEdge * 0.28;
            roughness = 0.30;
        }
        else if (skinMode < 10.5)
        {
            float crack = abs(sin(lp.x * 16.0 + lp.z * 27.0 + fbm(lp.yz * 11.0) * 6.5));
            rec = mix(skinB * 0.55, skinA, pow(1.0 - crack, 10.0));
            rec += vec3(1.0, 0.32, 0.03) * pow(1.0 - crack, 18.0) * (0.7 + 0.3 * sin(time * 3.0));
            roughness = 0.58;
        }
        else if (skinMode < 11.5)
        {
            float shard = sin(lp.x * 24.0 + lp.z * 19.0) * cos(lp.y * 21.0 - lp.z * 11.0);
            rec = mix(skinB, skinA, smoothstep(-0.18, 0.88, shard));
            rec += vec3(0.92, 0.99, 1.0) * pow(max(shard, 0.0), 12.0) * 0.5;
            roughness = 0.16;
        }
        else if (skinMode < 12.5)
        {
            float moon = sin(lp.x * 8.0 + lp.z * 6.0 + time * 0.35);
            float crack = abs(sin(lp.x * 22.0 + lp.y * 17.0 + fbm(lp.xz * 12.0) * 5.0));
            rec = mix(skinB, skinA, pow(1.0 - crack, 9.0) * 0.85 + smoothstep(0.5, 0.9, moon) * 0.3);
            roughness = 0.42;
        }
        else if (skinMode < 13.5)
        {
            float wave = sin(lp.z * 26.0 + lp.x * 10.0 + time * 2.0);
            float stripe = 1.0 - smoothstep(0.0, 0.06, abs(fract(lp.x * 14.0 + lp.z * 3.0) - 0.5));
            rec = mix(skinB, skinA, smoothstep(0.2, 0.9, wave) * 0.7);
            rec += skinA * stripe * 0.6;
            roughness = 0.34;
        }
        else if (skinMode < 14.5)
        {
            float vine = abs(sin(lp.x * 6.0 + lp.z * 4.0 + fbm(lp.xy * 4.0) * 3.5));
            float bloom = sin(lp.x * 9.0 + lp.z * 7.0 + fbm(lp.yz * 5.0) * 2.0);
            vec3 leaf = skinB * 3.6;
            float vein = smoothstep(0.0, 0.55, 1.0 - vine);
            rec = mix(leaf, mix(leaf, skinA, 0.55), vein * 0.60);
            rec = mix(rec, skinA, smoothstep(0.40, 0.92, bloom));
            rec = mix(rec, vec3(1.0, 0.80, 0.90),
                      smoothstep(0.75, 0.98, bloom) * 0.55);
            rec *= 0.90 + 0.16 * noise(lp.xz * 21.0);
            roughness = 0.38;
        }
        else if (skinMode < 15.5)
        {
            float band = floor(lp.z * 22.0 + lp.y * 9.0);
            float tear = step(0.70, fract(sin(band * 12.9898) * 43758.5453));
            float shard = sin(lp.x * 31.0 + lp.z * 24.0 + time * 0.7) *
                          cos(lp.z * 17.0 - lp.x * 9.0 + time * 0.35);
            vec2 grid = abs(fract(lp.xy * 16.0) - 0.5);
            float seam = 1.0 - smoothstep(0.0, 0.045, min(grid.x, grid.y));
            float pulse = 0.5 + 0.5 * sin(time * 3.2 + lp.z * 11.0 + lp.x * 7.0);
            rec = mix(skinB, skinA, smoothstep(-0.12, 0.82, shard));
            rec = mix(rec, vec3(1.0), smoothstep(0.70, 0.96, shard) * 0.82);
            rec = mix(rec, skinA, seam * (0.30 + 0.24 * pulse));
            rec = mix(rec, skinB * 0.35, tear * 0.55);
            roughness = 0.27;
        }
        else if (skinMode < 16.5)
        {
            float wisp = sin(lp.x * 12.0 + lp.z * 17.0 +
                             fbm(lp.xy * 7.0 + vec2(time * 0.10, 0.0)) * 5.0);
            float flame = 0.5 + 0.5 * sin(lp.z * 14.0 + lp.x * 9.0 + time * 1.1);
            rec = mix(skinB * 1.4, skinA, smoothstep(-0.20, 0.85, wisp));
            rec += skinA * pow(max(wisp, 0.0), 9.0) * 0.55;
            rec = mix(rec, vec3(0.95, 0.86, 1.0), smoothstep(0.72, 0.96, flame) * 0.30);
            roughness = 0.34;
        }
        else if (skinMode < 17.5)
        {
            vec2 cell = floor(lp.xz * 22.0);
            float block = step(0.62, fract(sin(cell.x * 12.9898 + cell.y * 78.233 +
                                                floor(lp.y * 14.0) * 37.719) * 43758.5453));
            float line = 1.0 - smoothstep(0.0, 0.06, abs(fract(lp.x * 26.0 + lp.z * 11.0) - 0.5));
            float jitter = sin(time * 8.0 + cell.y * 1.7);
            rec = mix(skinB, skinA, block * 0.85);
            rec = mix(rec, vec3(0.55, 0.98, 1.0), line * (0.30 + 0.25 * jitter));
            rec += skinA * pow(max(jitter, 0.0), 6.0) * block * 0.45;
            roughness = 0.22;
        }
        else if (skinMode < 18.5)
        {
            float scale = abs(sin(lp.x * 24.0 + lp.z * 19.0) * cos(lp.y * 17.0 - lp.z * 11.0));
            float flame = sin(lp.x * 13.0 + lp.z * 9.0 + fbm(lp.xy * 6.0) * 4.0 + time * 1.3);
            rec = mix(skinB * 1.6, skinA, smoothstep(0.25, 0.90, scale));
            rec += vec3(1.0, 0.38, 0.06) * pow(max(flame, 0.0), 10.0) * 0.75;
            rec = mix(rec, vec3(1.0, 0.92, 0.62), smoothstep(0.78, 0.98, flame) * 0.38);
            roughness = 0.42;
        }
        else if (skinMode < 19.5)
        {
            float petal = sin(lp.x * 18.0 + lp.z * 23.0 +
                              fbm(lp.xy * 5.0 + vec2(0.0, time * 0.12)) * 4.0);
            float drift = sin(lp.z * 12.0 + lp.x * 9.0 + time * 1.4);
            rec = mix(skinB * 1.5, skinA, smoothstep(-0.25, 0.85, petal));
            rec = mix(rec, vec3(1.0, 0.94, 0.97), smoothstep(0.76, 0.98, petal) * 0.55);
            rec += skinA * pow(max(drift, 0.0), 8.0) * 0.25;
            roughness = 0.36;
        }
        else if (skinMode < 20.5)
        {
            float bolt = abs(sin(lp.x * 27.0 + lp.z * 31.0 + fbm(lp.xy * 9.0) * 6.0 + time * 2.2));
            float glow = 0.5 + 0.5 * sin(lp.z * 22.0 + lp.x * 13.0 + time * 3.0);
            rec = mix(skinB, skinA, pow(1.0 - bolt, 10.0) * 0.92);
            rec += vec3(0.55, 0.90, 1.0) * pow(1.0 - bolt, 18.0) * (0.6 + 0.4 * glow);
            roughness = 0.28;
        }
        else if (skinMode < 21.5)
        {
            float flame = sin(lp.x * 15.0 + lp.z * 21.0 +
                              fbm(lp.yz * 6.0 + vec2(time * 0.2, 0.0)) * 4.5);
            float crack = abs(sin(lp.x * 19.0 + lp.z * 27.0 + time * 0.8));
            rec = mix(skinB * 1.6, skinA, smoothstep(-0.30, 0.88, flame));
            rec += vec3(1.0, 0.34, 0.05) * pow(1.0 - crack, 14.0) * 0.70;
            rec = mix(rec, vec3(1.0, 0.88, 0.55), smoothstep(0.80, 0.98, flame) * 0.35);
            roughness = 0.40;
        }
        else if (skinMode < 22.5)
        {
            float petal = sin(lp.x * 21.0 + lp.z * 15.0 +
                              fbm(lp.xy * 4.0 + vec2(time * 0.14, time * 0.05)) * 3.2);
            float branch = abs(sin(lp.z * 9.0 + lp.x * 6.0 + fbm(lp.xy * 3.0) * 2.0));
            rec = mix(skinB * 1.7, skinA, smoothstep(-0.18, 0.86, petal));
            rec = mix(rec, vec3(1.0, 0.92, 0.96), smoothstep(0.72, 0.98, petal) * 0.60);
            rec = mix(rec, skinB * 0.5, smoothstep(0.0, 0.08, 1.0 - branch) * 0.35);
            roughness = 0.34;
        }
        else if (skinMode < 23.5)
        {
            float stripe = sin(lp.z * 26.0 + lp.x * 12.0 + sin(lp.y * 15.0) * 1.8);
            float swirl = sin(lp.z * 12.0 - lp.y * 18.0 + time * 0.6);
            rec = mix(skinB, skinA, smoothstep(-0.25, 0.80, stripe));
            rec = mix(rec, vec3(1.0, 0.95, 0.98),
                      smoothstep(0.55, 0.95, swirl) * 0.65);
            roughness = 0.30;
        }
        else if (skinMode < 24.5)
        {
            float vein = abs(sin(lp.x * 17.0 + lp.z * 23.0 +
                                 sin(lp.y * 11.0) * 3.0 + time * 0.8));
            rec = mix(skinB * 1.4, skinA, smoothstep(0.10, 0.90, 1.0 - vein));
            rec = mix(rec, vec3(0.35, 0.95, 0.40),
                      pow(1.0 - vein, 12.0) * 0.40);
            roughness = 0.42;
        }
        else if (skinMode < 25.5)
        {
            // Asil Prime: inci beyazi govde + altin isleme + mor enerji damari.
            float trim = smoothstep(0.90, 0.995,
                                    abs(sin(lp.y * 9.0 + lp.z * 2.5 +
                                            sin(lp.x * 5.0) * 0.4)));
            float core = pow(1.0 - abs(sin(lp.z * 6.0 + sin(lp.x * 4.0) +
                                           time * 0.35 * skinSpeed)), 11.0);
            vec3 goldc = skinA;
            vec3 purple = skinEmission;
            rec = mix(skinPrimary, goldc, trim * 0.82);
            rec = mix(rec, purple * 0.55, core * 0.26);
            roughness = mix(0.26, 0.16, trim);
        }
        else
        {
            rec = mix(skinB, skinA, smoothstep(0.1, 0.9, lum));
            roughness = 0.55;
        }

        base = rec;
    }

    // Void ailesi: gercekci, nabiz atan yuzey isigi (cyan/mor).
    vec3 skinEmissive = vec3(0.0);
    if (skinMode > 1.5 && skinMode < 2.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 2.2 + fragLocal.z * 9.0 + fragLocal.x * 5.0);
        skinEmissive = skinA * (0.42 * fres + 0.10) * pulse;
        roughness = 0.26;
    }
    else if (skinMode > 13.5 && skinMode < 14.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 1.9 + fragLocal.z * 6.0 + fragLocal.x * 3.0);
        skinEmissive = vec3(1.0, 0.34, 0.64) * (0.16 * fres + 0.035) * pulse;
    }
    else if (skinMode > 14.5 && skinMode < 15.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 3.0 + fragLocal.z * 8.0 - fragLocal.x * 6.0);
        skinEmissive = vec3(0.72, 0.38, 1.0) * (0.30 * fres + 0.055) * pulse;
    }
    else if (skinMode > 15.5 && skinMode < 16.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 1.8 + fragLocal.z * 7.0 + fragLocal.x * 4.0);
        skinEmissive = vec3(0.66, 0.34, 1.0) * (0.20 * fres + 0.045) * pulse;
    }
    else if (skinMode > 16.5 && skinMode < 17.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.5 + 0.5 * sin(time * 9.0 + floor(fragLocal.z * 16.0));
        skinEmissive = mix(vec3(1.0, 0.25, 0.72), vec3(0.35, 0.95, 1.0), pulse) *
                       (0.24 * fres + 0.06) * (0.6 + 0.6 * pulse);
    }
    else if (skinMode > 17.5 && skinMode < 18.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 2.6 + fragLocal.z * 9.0 + fragLocal.x * 5.0);
        skinEmissive = vec3(1.0, 0.38, 0.08) * (0.26 * fres + 0.055) * pulse;
    }
    else if (skinMode > 18.5 && skinMode < 19.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.5 + 0.5 * sin(time * 2.1 + fragLocal.z * 7.0 + fragLocal.x * 4.0);
        skinEmissive = vec3(1.0, 0.52, 0.72) * (0.22 * fres + 0.05) * pulse;
    }
    else if (skinMode > 19.5 && skinMode < 20.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.5 + 0.5 * sin(time * 8.0 + fragLocal.z * 14.0);
        skinEmissive = vec3(0.36, 0.78, 1.0) * (0.30 * fres + 0.06) * (0.5 + 0.7 * pulse);
    }
    else if (skinMode > 20.5 && skinMode < 21.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 3.4 + fragLocal.z * 8.0 - fragLocal.x * 5.0);
        skinEmissive = vec3(1.0, 0.36, 0.06) * (0.28 * fres + 0.06) * pulse;
    }
    else if (skinMode > 21.5 && skinMode < 22.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 1.7 + fragLocal.z * 6.0 + fragLocal.x * 3.0);
        skinEmissive = vec3(1.0, 0.55, 0.74) * (0.18 * fres + 0.045) * pulse;
    }
    else if (skinMode > 22.5 && skinMode < 23.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.6 + 0.4 * sin(time * 2.6 + fragLocal.z * 9.0 + fragLocal.x * 5.0);
        skinEmissive = mix(vec3(1.0, 0.42, 0.72), vec3(0.45, 1.0, 0.94),
                           0.5 + 0.5 * sin(fragLocal.z * 14.0 + time * 1.3)) *
                       (0.16 * fres + 0.05) * pulse * skinBoost;
    }
    else if (skinMode > 23.5 && skinMode < 24.5)
    {
        float fres = fresnel(N, V);
        float pulse = 0.55 + 0.45 * sin(time * 2.0 + fragLocal.z * 7.0 - fragLocal.x * 4.0);
        skinEmissive = vec3(0.42, 1.0, 0.34) * (0.22 * fres + 0.05) * pulse * skinBoost;
    }
    else if (skinMode > 24.5 && skinMode < 25.5)
    {
        // Enerji cekirdegi: mor plazma nabzi + altin fresnel kenar.
        float fres = fresnel(N, V);
        float pulse = 0.55 + 0.45 * sin(time * 2.2 * skinSpeed +
                                        fragLocal.z * 7.0 + fragLocal.x * 4.0);
        float core = pow(1.0 - abs(sin(fragLocal.z * 7.0 +
                                       sin(fragLocal.x * 5.0) +
                                       time * 0.5 * skinSpeed)), 10.0);
        vec3 purple = skinEmission;
        vec3 gold = skinA;
        skinEmissive = purple * (0.015 + core * 0.42) * pulse *
                       skinStrength * skinBoost
                     + gold * fres * 0.10 * skinBoost;
        roughness = 0.20;
    }

    // Directional lighting.
    vec3 L = normalize(
        mix(
            vec3(0.45, 0.85, 0.30),
            vec3(0.32, 0.58, -0.75),
            vm
        )
    );

    float NdotL = max(dot(N, L), 0.0);
    float NdotV = max(dot(N, V), 0.0);

    vec3 H = normalize(L + V);

    // Ambient sky lighting.
    float skyFactor = N.y * 0.5 + 0.5;

    vec3 skyColor = vec3(0.38, 0.46, 0.62);
    vec3 groundColor = vec3(0.18, 0.16, 0.14);

    vec3 ambient = mix(
        groundColor,
        skyColor,
        skyFactor
    );

    ambient *= mix(1.0, 1.2, vm);

    // Diffuse.
    vec3 lightColor = vec3(1.0, 0.94, 0.82);

    float diffuse = NdotL;

    diffuse *= mix(1.05, 0.68, vm);

    // Blinn-Phong specular.
    float shininess = mix(64.0, 12.0, roughness);

    float specular = pow(
        max(dot(N, H), 0.0),
        shininess
    );

    specular *= mix(0.42, 0.12, roughness);
    specular *= mix(1.0, 0.55, vm);

    // Fresnel.
    float F = fresnel(N, V);

    float rim = F * mix(0.16, 0.28, vm);

    vec3 rimColor = vec3(0.42, 0.58, 0.78);

    // Final lighting.
    vec3 color =
        base * ambient * ao +
        base * lightColor * diffuse * ao +
        lightColor * specular +
        rimColor * rim +
        skinEmissive * 1.6;

    // Distance fog.
    float distanceToCamera = length(viewPos - fragPosition);

    float fog = 1.0 - exp(
        -distanceToCamera * 0.010
    );

    vec3 fogColor = mix(
        vec3(0.62, 0.69, 0.77),
        vec3(0.20, 0.25, 0.34),
        vm
    );

    fog = clamp(fog, 0.0, 0.85);
    fog *= mix(1.0, 0.15, vm);

    color = mix(color, fogColor, fog);

    finalColor = vec4(color, colDiffuse.a * fragColor.a);
}
"""

VS_TORNADO = """#version 330

in vec3 vertexPosition;
in vec2 vertexTexCoord;
in vec3 vertexNormal;
in vec4 vertexColor;

uniform mat4 mvp;
uniform mat4 matModel;
uniform float time;

out vec3 fragLocal;
out vec2 fragTexCoord;

void main()
{
    vec3 p = vertexPosition;
    float h = clamp(p.y, 0.0, 1.0);
    float wob = (1.0 - h) * 0.045;

    p.x += sin(time * 2.4 + h * 8.0) * wob;
    p.z += cos(time * 2.0 + h * 7.0) * wob;

    fragLocal = vertexPosition;
    fragTexCoord = vertexTexCoord;

    gl_Position = mvp * vec4(p, 1.0);
}
"""

FS_TORNADO = """#version 330

in vec3 fragLocal;
in vec2 fragTexCoord;

uniform float time;
uniform float intensity;
uniform float seed;

out vec4 finalColor;

float hash(vec2 p)
{
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p)
{
    vec2 i = floor(p);
    vec2 f = fract(p);

    f = f * f * (3.0 - 2.0 * f);

    float a = hash(i);
    float b = hash(i + vec2(1.0, 0.0));
    float c = hash(i + vec2(0.0, 1.0));
    float d = hash(i + vec2(1.0, 1.0));

    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p)
{
    float value = 0.0;
    float amplitude = 0.5;

    for (int i = 0; i < 4; i++)
    {
        value += noise(p) * amplitude;
        p *= 2.03;
        amplitude *= 0.5;
    }

    return value;
}

void main()
{
    float h = clamp(fragLocal.y, 0.0, 1.0);
    float ang = atan(fragLocal.z, fragLocal.x);
    float t = time + seed * 13.0;

    float turb = fbm(vec2(ang * 1.6 + t * 0.55,
                          h * 4.2 - t * 1.15 + seed * 7.0));

    float band = 0.5 + 0.5 * sin(ang * 3.0 + h * 15.0 - t * 6.4 + turb * 4.2);
    float fine = 0.5 + 0.5 * sin(ang * 9.0 - h * 32.0 + t * 11.0 + turb * 3.0);

    float vein = smoothstep(0.42, 0.95, band);
    float core = pow(fine, 7.0);

    float a = vein * 0.52 + core * 0.48;
    a *= smoothstep(0.02, 0.14, h) * (1.0 - smoothstep(0.80, 1.0, h));
    a *= 0.82 + 0.18 * sin(t * 7.0 + h * 18.0);
    a *= intensity;
    a = clamp(a, 0.0, 1.0);

    vec3 deep = vec3(0.55, 0.05, 0.04);
    vec3 hot = vec3(1.0, 0.30, 0.10);
    vec3 white = vec3(1.0, 0.84, 0.64);

    vec3 col = mix(deep, hot, smoothstep(0.05, 0.72, band));
    col = mix(col, white, core * 0.75);

    finalColor = vec4(col, a);
}
"""

VS_POST = """#version 330

in vec3 vertexPosition;
in vec2 vertexTexCoord;
in vec4 vertexColor;

uniform mat4 mvp;

out vec2 fragTexCoord;
out vec4 fragColor;

void main()
{
    fragTexCoord = vertexTexCoord;
    fragColor = vertexColor;

    gl_Position = mvp * vec4(vertexPosition, 1.0);
}
"""

FS_POST = """#version 330

in vec2 fragTexCoord;
in vec4 fragColor;

uniform sampler2D texture0;
uniform vec4 colDiffuse;

uniform vec2 res;
uniform float time;
uniform float wave;
uniform float hurt;
uniform float digital;
uniform float ult;
uniform float fx;

out vec4 finalColor;

float hash(vec2 p)
{
    return fract(
        sin(dot(p, vec2(127.1, 311.7))) * 43758.5453
    );
}

vec3 aces(vec3 x)
{
    return clamp(
        (x * (2.51 * x + 0.03)) /
        (x * (2.43 * x + 0.59) + 0.14),
        0.0,
        1.0
    );
}

void main()
{
    vec2 uv = fragTexCoord;

    float asp = res.x / max(res.y, 1.0);

    // Digital glitch.
    if (digital > 0.01)
    {
        float row = floor(uv.y * 48.0);

        float glitch = step(
            0.92,
            hash(vec2(row, floor(time * 12.0)))
        );

        uv.x += glitch *
            (hash(vec2(row, time)) - 0.5) *
            0.07 * digital;
    }

    float m = 0.0;
    float glyph = 0.0;
    float edge = 0.0;

    // Wave distortion.
    if (wave >= 0.0)
    {
        vec2 p = (uv - 0.5) * vec2(asp, 1.0);

        float r = length(p);
        float front = wave * 1.7;
        float d = front - r;

        m = smoothstep(0.0, 0.02, d) *
            (1.0 - smoothstep(0.0, 0.36, d));

        edge = exp(-abs(d) * 60.0);

        vec2 direction = normalize(p + vec2(0.00001));

        uv += direction *
            sin(d * 55.0) *
            0.006 *
            (m + edge) *
            vec2(1.0 / asp, 1.0);

        float cs = 0.052;

        vec2 q = p / cs;
        vec2 cell = floor(q);
        vec2 lp = fract(q) * 2.0 - 1.0;

        float one = step(
            0.5,
            hash(cell + floor(time * 9.0))
        );

        float z = abs(
            length(lp * vec2(1.25, 0.85)) - 0.78
        );

        float g0 = 1.0 - smoothstep(0.10, 0.20, z);

        float bar =
            (1.0 - smoothstep(0.12, 0.20, abs(lp.x))) *
            (1.0 - smoothstep(0.76, 0.86, abs(lp.y)));

        float flg =
            (1.0 - smoothstep(
                0.10,
                0.18,
                abs(lp.y - 0.75 - lp.x)
            )) *
            step(lp.x, 0.0) *
            step(-0.6, lp.x);

        glyph = mix(
            g0,
            max(bar, flg),
            one
        ) * (0.45 + 0.55 * hash(cell * 1.7)) * m;
    }

    // Chromatic aberration.
    vec2 off = (uv - 0.5) *
        (0.002 + hurt * 0.012 + m * 0.01) *
        (fx > 0.5 ? 1.0 : 0.0);

    vec3 col;

    col.r = texture(texture0, uv + off).r;
    col.g = texture(texture0, uv).g;
    col.b = texture(texture0, uv - off).b;

    if (fx > 0.5)
    {
        // Bloom.
        vec3 bloom = vec3(0.0);

        for (int i = 0; i < 8; i++)
        {
            float angle = float(i) * 0.785398;

            vec2 direction = vec2(
                cos(angle),
                sin(angle)
            );

            vec3 sample1 = texture(
                texture0,
                uv + direction * 3.0 / res
            ).rgb;

            vec3 sample2 = texture(
                texture0,
                uv + direction * 9.0 / res
            ).rgb;

            bloom += max(sample1 - 0.72, 0.0);
            bloom += max(sample2 - 0.72, 0.0) * 0.7;
        }

        col += bloom * 0.10;

        // HDR tone mapping.
        col = mix(
            col,
            aces(col * 1.22),
            0.75
        );

        // Saturation.
        float lum = dot(
            col,
            vec3(0.299, 0.587, 0.114)
        );

        col = mix(
            vec3(lum),
            col,
            1.12
        );

        // Cinematic vignette.
        float vignetteDistance = length(
            (uv - 0.5) * vec2(asp * 0.75, 1.0)
        );

        float vignette = smoothstep(
            1.0,
            0.3,
            vignetteDistance
        );

        col *= mix(1.0, vignette, 0.6);

        // Film grain.
        float grain = hash(
            uv * res + time
        ) - 0.5;

        col += grain * 0.035;
    }

    // Wave energy.
    col += vec3(0.10, 1.0, 0.78) *
        (glyph * 1.7 + edge * m * 0.9);

    // Digital mode.
    if (digital > 0.01)
    {
        float lum = dot(
            col,
            vec3(0.299, 0.587, 0.114)
        );

        col = mix(
            col,
            vec3(lum) * vec3(0.35, 1.0, 0.8) * 1.2,
            digital * 0.75
        );

        float scanline = sin(
            uv.y * res.y * 1.6
        );

        col *= 1.0 - digital * 0.18 * scanline;
    }

    // Ultimate effect.
    if (ult > 0.01)
    {
        col = mix(
            col,
            col * vec3(1.12, 0.78, 0.95),
            ult * 0.4
        );

        float energy = 0.6 + 0.4 * sin(time * 6.0);

        col += vec3(0.5, 0.0, 0.25) *
            ult *
            pow(length(uv - 0.5) * 1.5, 3.0) *
            energy;
    }

    // Damage effect.
    col += vec3(0.65, 0.0, 0.0) *
        hurt *
        pow(length(uv - 0.5) * 1.5, 2.0);

    finalColor = vec4(col, 1.0);
}
"""
