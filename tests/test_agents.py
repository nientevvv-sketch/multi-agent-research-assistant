
import os
import pytest
from unittest.mock import patch

with patch.dict(os.environ, {"GEMINI_API_KEY": "test-api-key"}):
    from src.agents import ResearchAgent


MOCK_SEARCH_RESULTS = [
    {
        "title": "AI Research",
        "url": "https://example.com/ai",
        "body": "Artificial intelligence research.",
        "source_type": "Wikipedia article"
    },
    {
        "title": "Machine Learning in Finance",
        "url": "https://arxiv.org/abs/2401.12345",
        "body": "A study of machine learning in financial risk.",
        "authors": ["John Smith", "Jane Doe"],
        "published": "2024-01-20T10:00:00Z",
        "source_type": "arXiv research paper"
    }
]


def test_research_agent_returns_response():
    with patch(
        "src.agents.combined_search",
        return_value=MOCK_SEARCH_RESULTS
    ) as mock_search, patch(
        "src.agents.fetch_url",
        return_value="Full page content about AI."
    ) as mock_fetch, patch(
        "src.agents.extract_pdf_text",
        return_value="PDF content about AI."
    ) as mock_extract, patch(
        "src.agents.generate_response",
        return_value="Research result"
    ) as mock_generate:

        agent = ResearchAgent()
        result = agent.run("Study AI")

        assert result["research_material"] == "Research result"
        assert len(result["sources"]) == 2
        assert result["sources"][0]["title"] == "AI Research"
        assert result["sources"][1]["title"] == "Machine Learning in Finance"
        assert result["sources"][1]["authors"] == ["John Smith", "Jane Doe"]

        mock_search.assert_called_once_with("Study AI", max_results=10)
        mock_fetch.assert_called_once_with(
            "https://example.com/ai",
            max_length=3000
        )
        mock_generate.assert_called_once()


def test_research_agent_rejects_empty_query():
    agent = ResearchAgent()

    with patch("src.agents.combined_search") as mock_search:
        with pytest.raises(ValueError):
            agent.run("")

        with pytest.raises(ValueError):
            agent.run("   ")

        mock_search.assert_not_called()


def test_research_agent_uses_system_prompt():
    with patch(
        "src.agents.combined_search",
        return_value=MOCK_SEARCH_RESULTS
    ), patch(
        "src.agents.fetch_url",
        return_value="AI research description."
    ), patch(
        "src.agents.generate_response",
        return_value="Research response"
    ) as mock_generate:

        agent = ResearchAgent()
        query = "artificial intelligence research"
        agent.run(query)

        full_prompt = mock_generate.call_args.args[0]

        assert agent.system_prompt in full_prompt
        assert query in full_prompt
        assert "https://example.com/ai" in full_prompt
        assert "AI research description." in full_prompt


def test_research_agent_handles_empty_search_results():
    with patch(
        "src.agents.combined_search",
        return_value=[]
    ), patch(
        "src.agents.fetch_url"
    ) as mock_fetch, patch(
    "src.agents.extract_pdf_text"
    ) as mock_extract, patch(
    "src.agents.generate_response"
    ) as mock_generate:

        agent = ResearchAgent()
        result = agent.run("Unknown topic")

        assert result["research_material"] == (
            "Не удалось получить материалы из веб-поиска."
        )
        assert result["sources"] == []

        mock_fetch.assert_not_called()
        mock_generate.assert_not_called()


def test_research_agent_uses_search_snippet_if_fetch_fails():
    with patch(
        "src.agents.combined_search",
        return_value=MOCK_SEARCH_RESULTS
    ), patch(
        "src.agents.fetch_url",
        side_effect=RuntimeError("Connection timeout")
    ), patch(
        "src.agents.generate_response",
        return_value="Research response"
    ) as mock_generate:

        agent = ResearchAgent()
        agent.run("Study AI")

        full_prompt = mock_generate.call_args.args[0]

        assert "Artificial intelligence research." in full_prompt
        assert "https://example.com/ai" in full_prompt


def test_research_agent_includes_arxiv_metadata():
    with patch(
        "src.agents.combined_search",
        return_value=MOCK_SEARCH_RESULTS
    ), patch(
        "src.agents.fetch_url"
    ) as mock_fetch, patch(
        "src.agents.generate_response",
        return_value="Research response"
    ) as mock_generate:

        agent = ResearchAgent()
        agent.run("machine learning financial risk")

        full_prompt = mock_generate.call_args.args[0]

        assert "arXiv research paper" in full_prompt
        assert "John Smith" in full_prompt
        assert "Jane Doe" in full_prompt
        assert "2024-01-20" in full_prompt
        assert "A study of machine learning in financial risk." in full_prompt

        mock_fetch.assert_not_called()


def test_research_agent_ranks_relevant_sources_first():
    query = "machine learning financial risk"

    related = {
        "title": "Machine Learning Models",
        "url": "https://example.com/ml",
        "body": "Machine learning methods and models.",
        "source_type": "Wikipedia article"
    }

    direct = {
        "title": "Machine Learning for Financial Risk",
        "url": "https://example.com/finance",
        "body": "Machine learning models for financial risk prediction.",
        "source_type": "Wikipedia article"
    }

    with patch(
        "src.agents.combined_search",
        return_value=[related, direct]
    ), patch(
        "src.agents.fetch_url",
        return_value="Research content."
    ), patch(
        "src.agents.generate_response",
        return_value="Research response"
    ):

        agent = ResearchAgent()
        result = agent.run(query)

        assert len(result["sources"]) == 2

        assert result["sources"][0]["title"] == (
            "Machine Learning for Financial Risk"
        )
        assert result["sources"][0]["relevance_category"] == "direct"

        assert result["sources"][1]["title"] == (
            "Machine Learning Models"
        )
        assert result["sources"][1]["relevance_category"] == "related"

def test_research_agent_excludes_irrelevant_sources():
    query = "banking fraud detection"

    irrelevant = {
        "title": "Forest Growth and Tree Measurements",
        "url": "https://example.com/forest",
        "body": "Tree diameter, forest biomass and vegetation.",
        "source_type": "arXiv research paper"
    }

    with patch(
        "src.agents.combined_search",
        return_value=[irrelevant]
    ), patch(
        "src.agents.extract_pdf_text"
    ), patch(
        "src.agents.generate_response"
    ) as mock_generate:

        agent = ResearchAgent()
        result = agent.run(query)

        assert result["sources"] == []
        mock_generate.assert_not_called()
def test_classify_source_direct():
    result = ResearchAgent._classify_source(
        query="banking fraud detection",
        title="Banking Fraud Detection Using Machine Learning",
        abstract="A study of fraud detection in banking systems."
    )

    assert result == "direct"


def test_classify_source_related():
    result = ResearchAgent._classify_source(
        query="banking fraud detection",
        title="Financial Transaction Monitoring",
        abstract="A study of suspicious banking transactions."
    )

    assert result == "related"


def test_classify_source_general():
    result = ResearchAgent._classify_source(
        query="banking fraud detection",
        title="Artificial Intelligence Applications",
        abstract="An overview of modern computational technologies."
    )

    assert result == "general"


def test_classify_source_with_generic_query():
    result = ResearchAgent._classify_source(
        query="artificial intelligence machine learning",
        title="Deep Learning Models",
        abstract="Neural network architectures and training."
    )

    assert result == "general"
def test_classify_source_does_not_promote_generic_overlap():
    result = ResearchAgent._classify_source(
        query="banking fraud detection",
        title="Artificial Intelligence Models",
        abstract="Machine learning systems and neural networks."
    )

    assert result == "general"
