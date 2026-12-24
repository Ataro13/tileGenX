// Paints earth, cave wall and living water where the tiles carry their marker colour.
// Everything is placed by the position in the world, so big areas never repeat per tile.
shader_type canvas_item;

uniform sampler2D earth : repeat_enable, filter_nearest;
uniform sampler2D wall : repeat_enable, filter_nearest;
uniform float grid_offset = 2.0;   // the y of the tile layer

varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

vec3 water_colour(vec2 p, float depth) {
	vec3 colour = mix(vec3(0.20, 0.55, 0.66), vec3(0.09, 0.24, 0.42), depth);
	float caustic = sin(p.x * 0.09 + TIME * 1.1 + sin(p.y * 0.08)) * sin(p.y * 0.15 - TIME * 1.4 + sin(p.x * 0.05));
	if (caustic > 0.72) {
		colour += vec3(0.10, 0.22, 0.22);
	} else if (caustic < -0.82) {
		colour -= vec3(0.03, 0.06, 0.07);
	}
	// little sparks of starlight
	vec2 cell = floor((p + vec2(TIME * 7.0, 0.0)) / vec2(14.0, 10.0));
	float chance = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
	if (chance > 0.975 && fract(chance * 37.0 + TIME * 0.6) < 0.35) {
		colour = vec3(0.86, 0.98, 1.0);
	}
	return colour;
}

void fragment() {
	int marker = int(round(COLOR.a * 255.0));
	vec2 p = floor(world);
	if (marker == 250) {
		COLOR = vec4(texture(earth, p / 384.0).rgb, 1.0);
	} else if (marker == 249) {
		COLOR = vec4(texture(wall, p / vec2(1024.0, 640.0)).rgb, 1.0);
	} else if (marker == 248) {
		vec2 q = floor(world / 2.0) * 2.0;
		float local = mod(world.y - grid_offset, 32.0);
		float wave = 7.0 + 2.5 * sin(q.x * 0.11 + TIME * 2.4) + 1.5 * sin(q.x * 0.047 - TIME * 1.7);
		if (local < wave) {
			COLOR = vec4(0.0);
		} else if (local < wave + 3.0) {
			COLOR = vec4(0.82, 0.98, 0.97, 0.95);
		} else if (local < wave + 7.0) {
			COLOR = vec4(0.38, 0.78, 0.82, 0.90);
		} else {
			COLOR = vec4(water_colour(q, smoothstep(12.0, 32.0, local) * 0.35), 0.90);
		}
	} else if (marker == 247) {
		vec2 q = floor(world / 2.0) * 2.0;
		float depth = clamp(0.35 + (world.y - 510.0) / 260.0, 0.35, 1.0);
		COLOR = vec4(water_colour(q, depth), 0.93);
	}
}
