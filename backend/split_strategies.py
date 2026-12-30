from abc import ABC, abstractmethod

class InvalidSplit(Exception):
    pass


class SplitStrategy(ABC):
    @abstractmethod
    def calculate_shares(self, amount_paise : int) -> dict[int, int]:
        pass


class EqualSplit(SplitStrategy):
    def __init__(self, membership_ids : list) -> None:
        self.participants = membership_ids

    def calculate_shares(self, amount_paise : int) -> dict[int, int]:
        if not self.participants:
            raise InvalidSplit("No Participants Selected")
        if len(set(self.participants)) != len(self.participants):
            raise InvalidSplit("Duplicate Participants")
        if amount_paise < len(self.participants):
            raise InvalidSplit("Shares cant be 0")

        ans_dict = {}
        sorted_participants = sorted(self.participants)

        split_amount = amount_paise // len(sorted_participants)
        for el in sorted_participants:
            ans_dict[el] = split_amount
        
        left_overs = amount_paise % len(sorted_participants)
        for el in sorted_participants[:left_overs]:
            ans_dict[el] += 1

        return ans_dict


class ExactSplit(SplitStrategy):
    def __init__(self, split_amount : dict[int, int]) -> None:
        self.splits = split_amount

    def calculate_shares(self, amount_paise : int) -> dict[int, int]:
        if not self.splits:
            raise InvalidSplit("No Splits Shared")
        if sum(self.splits.values()) != amount_paise:
            raise InvalidSplit("Shares doesn't add up to amount")
        for v in self.splits.values():
            if v <= 0:
                raise InvalidSplit("Shares must be greater than 0")
        
        return self.splits