const GAME_FONT_CLASS = "game-font";
const GAME_FONTS = ['20px "Park Medium"', '20px "Park Small"'];

/** Switches the page to the game's own font once the user's installation has provided it. */
export async function enableGameFont(): Promise<void> {
  try {
    const loaded = await Promise.all(GAME_FONTS.map((font) => document.fonts.load(font)));
    if (loaded.every((faces) => faces.length > 0)) document.documentElement.classList.add(GAME_FONT_CLASS);
  } catch {
    document.documentElement.classList.remove(GAME_FONT_CLASS);
  }
}
