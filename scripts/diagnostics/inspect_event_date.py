from collectors.game_data import get_game_data

game_id = "401926161"

data = get_game_data(game_id)

print("TOP-LEVEL KEYS:")
print(data.keys())

print("\nHEADER:")
print(data.get("header"))
