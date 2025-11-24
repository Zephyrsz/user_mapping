import pandas as pd

# read the file, '|' as separator
df = pd.read_csv("raw_data/user_bet_machine_list.csv", sep="|")

# append '_102' to account_id
df["account_id"] = df["account_id"].astype(str) + "_102"

# save back to csv with '|' as separator (no index column)
df.to_csv("raw_data/user_bet_machine_list_fixedls.csv", sep="|", index=False)