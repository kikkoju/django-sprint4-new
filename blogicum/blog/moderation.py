import torch
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
)

from functools import lru_cache
from core.constants import TOXICITY_THRESHOLD

MODEL_NAME = 'cointegrated/rubert-tiny-toxicity'


@lru_cache(maxsize=1)
def _load_model():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
    model.eval()
    return tokenizer, model


def get_toxicity_score(text: str) -> float:
    """Вернуть итоговую оценку токсичности от 0 до 1."""
    tokenizer, model = _load_model()
    inputs = tokenizer(
        text,
        return_tensors='pt',
        truncation=True,
        padding=True,
    )

    with torch.inference_mode():
        logits = model(**inputs).logits[0]
        probabilities = torch.sigmoid(logits).cpu()

    non_toxic_probability = probabilities[0].item()
    dangerous_probability = probabilities[-1].item()

    return (
        1
        - non_toxic_probability
        * (1 - dangerous_probability)
    )


def is_toxic(text: str) -> bool:
    """Определить, считается ли текст токсичным."""
    return get_toxicity_score(text) >= TOXICITY_THRESHOLD


def main() -> None:
    """Проверять комментарии, введёные пользователем."""
    print(
        '\nВведите комментарий. '
        'Чтобы завершить программу, отправьте пустую строку.'
    )

    while True:
        text = input('\nКомментарий: ').strip()

        if not text:
            break

        score = get_toxicity_score(text)
        result = (
            'REJECTED'
            if score >= TOXICITY_THRESHOLD
            else 'OK'
        )

        print(f'Оценка токсичности: {score:.4f}')
        print(f'Результат: {result}')


if __name__ == '__main__':
    main()
