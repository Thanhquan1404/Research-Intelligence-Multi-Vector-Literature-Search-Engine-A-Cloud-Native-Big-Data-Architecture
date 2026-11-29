"""Unit tests for MultiVectorSearchValidator."""

import unittest

from src.application.DTO.search.MultiVectorSearchRequestDTO import (
    MultiVectorSearchRequestDTO,
)
from src.application.Features.search.MultiVectorSearchValidator import (
    MultiVectorSearchValidator,
)


class TestMultiVectorSearchValidator(unittest.TestCase):
    def test_valid_request_passes(self):
        validator = MultiVectorSearchValidator()
        dto = MultiVectorSearchRequestDTO(query="transformer self-attention", top_k=5)
        validator.validate(dto)  # Should not raise

    def test_empty_or_whitespace_query_raises(self):
        validator = MultiVectorSearchValidator()
        dto = MultiVectorSearchRequestDTO(query="   ", top_k=5)
        with self.assertRaises(ValueError):
            validator.validate(dto)

    def test_top_k_100_allowed_and_above_100_rejected(self):
        from pydantic import ValidationError

        validator = MultiVectorSearchValidator()
        dto_100 = MultiVectorSearchRequestDTO(query="scientific literature retrieval", top_k=100)
        validator.validate(dto_100)
        with self.assertRaises(ValidationError):
            MultiVectorSearchRequestDTO(query="scientific literature retrieval", top_k=101)

    def test_query_too_short_raises(self):
        validator = MultiVectorSearchValidator(min_query_chars=15)
        dto = MultiVectorSearchRequestDTO(query="transformer", top_k=5)
        with self.assertRaises(ValueError):
            validator.validate(dto)

    def test_top_k_100_allowed_and_above_100_rejected(self):
        from pydantic import ValidationError

        validator = MultiVectorSearchValidator()
        dto_100 = MultiVectorSearchRequestDTO(query="scientific literature retrieval", top_k=100)
        validator.validate(dto_100)
        with self.assertRaises(ValidationError):
            MultiVectorSearchRequestDTO(query="scientific literature retrieval", top_k=101)

    def test_query_too_long_raises(self):
        validator = MultiVectorSearchValidator(max_query_chars=20)
        dto = MultiVectorSearchRequestDTO(query="a" * 25, top_k=5)
        with self.assertRaises(ValueError):
            validator.validate(dto)

    def test_top_k_100_allowed_and_above_100_rejected(self):
        from pydantic import ValidationError

        validator = MultiVectorSearchValidator()
        dto_100 = MultiVectorSearchRequestDTO(query="scientific literature retrieval", top_k=100)
        validator.validate(dto_100)
        with self.assertRaises(ValidationError):
            MultiVectorSearchRequestDTO(query="scientific literature retrieval", top_k=101)


if __name__ == "__main__":
    unittest.main()
