# AMERICANO: Argument Generation System

AMERICANO is a Python implementation of the argument generation system described in the paper "AMERICANO: Argument Generation with Discourse-driven Decomposition and Agent Interaction" (INLG 2024).

## Overview

This system generates persuasive counterarguments for given propositions using a discourse-driven approach that decomposes argument generation into four sequential actions:

1. **Claim Generation**: Generate multiple claim candidates and select the best one
2. **Reasoning Generation**: Create detailed logical reasoning to support the claim
3. **Concession Generation**: Acknowledge opposing viewpoints and potential limitations
4. **Argument Generation**: Integrate all components into a coherent final argument

## Features

- **Discourse-driven decomposition**: Structured approach based on argumentation theory
- **Multi-candidate generation**: Generate multiple claim candidates and select the best
- **Zero-shot prompting**: No model training required
- **Configurable parameters**: Customizable generation settings
- **Rate limiting**: Built-in API rate limiting for OpenAI
- **Interactive mode**: Command-line interface for easy testing

## Installation

1. Clone or download this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up your OpenAI API key:
   ```bash
   cp .env.example .env
   # Edit .env and add your OpenAI API key
   ```

## Quick Start

### Basic Usage

```bash
# Generate a counterargument for a proposition
python main.py --proposition "Voting should be mandatory" --verbose

# Save result to file
python main.py --proposition "Climate change is not real" --output result.json

# Interactive mode
python main.py --interactive
```

### Python API

```python
from config import Config
from llm_service import LLMService
from prompt_manager import PromptManager
from argument_generator import ArgumentGenerator

# Initialize services
llm_service = LLMService(Config.OPENAI_API_KEY, Config.DEFAULT_MODEL)
prompt_manager = PromptManager(Config.PROMPTS_DIR)
generator = ArgumentGenerator(llm_service, prompt_manager)

# Generate counterargument
result = generator.generate_counterargument("People shouldn't change gender")

print(f"Claim: {result.components.claim}")
print(f"Reasoning: {result.components.reasoning}")
print(f"Concession: {result.components.concession}")
print(f"Final Argument: {result.components.final_argument}")
```

## Configuration

The system can be configured through environment variables or a `.env` file:

```bash
# OpenAI API settings
OPENAI_API_KEY=your-api-key-here
DEFAULT_MODEL=gpt-4

# Generation parameters
NUM_CLAIM_CANDIDATES=5
NUM_RANKING_VOTES=3
TEMPERATURE=0.7
MAX_TOKENS=512

# Component-specific temperatures
CLAIM_TEMPERATURE=0.8
REASONING_TEMPERATURE=0.7
CONCESSION_TEMPERATURE=0.6
ARGUMENT_TEMPERATURE=0.7
```

## File Structure

```
americano/
├── main.py                 # Main entry point
├── argument_generator.py   # Core argument generation logic
├── llm_service.py         # OpenAI API interface
├── prompt_manager.py      # Prompt template management
├── data_models.py         # Data structures and exceptions
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── prompts/              # Prompt templates
│   ├── claim_generation.txt
│   ├── claim_ranking.txt
│   ├── reasoning_generation.txt
│   ├── concession_generation.txt
│   └── argument_generation.txt
└── examples/             # Usage examples
    ├── sample_input.txt
    └── sample_output.json
```

## Command Line Options

```bash
python main.py [OPTIONS]

Options:
  -p, --proposition TEXT    Proposition to generate counterargument for
  -o, --output TEXT        Output file to save result (JSON format)
  -i, --interactive        Run in interactive mode
  -v, --verbose           Print detailed output
  --model TEXT            LLM model to use (default: gpt-4)
  --config TEXT           Path to configuration file (JSON format)
  -h, --help              Show help message
```

## Examples

### Example 1: Basic Usage

```bash
python main.py --proposition "Social media should be banned for children" --verbose
```

Output:
```
=== COUNTERARGUMENT GENERATED ===
Proposition: Social media should be banned for children

Claim: Children should not be completely banned from social media, as it can provide valuable educational opportunities and help them develop digital literacy skills essential for the modern world.

Reasoning: Social media platforms offer numerous educational resources, creative outlets, and opportunities for children to connect with peers who share similar interests or experiences. When used with proper supervision and digital literacy education, social media can help children develop critical thinking skills about online content, learn to navigate digital spaces safely, and build technological competence that will be crucial for their future academic and professional success.

Concession: While concerns about cyberbullying, privacy, and age-inappropriate content on social media are valid and require serious attention, a complete ban may not be the most effective solution.

Final Argument: The proposition that social media should be banned for children overlooks the potential benefits and educational opportunities these platforms can provide when used appropriately. Children should not be completely banned from social media, as it can provide valuable educational opportunities and help them develop digital literacy skills essential for the modern world. Social media platforms offer numerous educational resources, creative outlets, and opportunities for children to connect with peers who share similar interests or experiences. When used with proper supervision and digital literacy education, social media can help children develop critical thinking skills about online content, learn to navigate digital spaces safely, and build technological competence that will be crucial for their future academic and professional success. While concerns about cyberbullying, privacy, and age-inappropriate content on social media are valid and require serious attention, a complete ban may not be the most effective solution. Instead, a more balanced approach involving parental guidance, age-appropriate platforms, and comprehensive digital literacy education would better serve children's development while addressing legitimate safety concerns.

Generation Time: 32.18 seconds
```

### Example 2: Interactive Mode

```bash
python main.py --interactive
```

```
AMERICANO Argument Generation System
========================================
Enter propositions to generate counterarguments.
Type 'quit' or 'exit' to stop.

Proposition: Homework should be abolished in schools

Generating counterargument...
[Generated counterargument appears here]

Proposition: quit
Goodbye!
```

## Customizing Prompts

You can modify the prompt templates in the `prompts/` directory to customize the generation behavior:

- `claim_generation.txt`: Template for generating claim candidates
- `claim_ranking.txt`: Template for ranking and selecting claims
- `reasoning_generation.txt`: Template for generating supporting reasoning
- `concession_generation.txt`: Template for generating concessions
- `argument_generation.txt`: Template for final argument synthesis

## Error Handling

The system includes comprehensive error handling:

- **API errors**: Automatic retry with exponential backoff
- **Rate limiting**: Built-in rate limiting to respect API limits
- **Validation**: Input validation and configuration checking
- **Logging**: Detailed logging for debugging and monitoring

## Performance Considerations

- **Token usage**: The system uses approximately 1000-2000 tokens per generation
- **Generation time**: Typical generation takes 20-40 seconds depending on model and complexity
- **Rate limits**: Respects OpenAI API rate limits (default: 60 requests/minute)
- **Cost estimation**: Built-in cost estimation for budget planning

## Troubleshooting

### Common Issues

1. **API Key Error**
   ```
   Error: OPENAI_API_KEY is required
   ```
   Solution: Set your OpenAI API key in the `.env` file

2. **Template Not Found**
   ```
   Error: Template file not found: prompts/claim_generation.txt
   ```
   Solution: Ensure all prompt template files are present in the `prompts/` directory

3. **Rate Limit Exceeded**
   ```
   Error: Rate limit exceeded
   ```
   Solution: The system will automatically wait and retry. You can adjust `REQUESTS_PER_MINUTE` in configuration.

### Debug Mode

Enable debug logging for detailed information:

```bash
export LOG_LEVEL=DEBUG
python main.py --proposition "Your proposition here" --verbose
```

## Contributing

This implementation is based on the research paper:

```
Hu, Z., Chan, H. P., & Yin, Y. (2024). AMERICANO: Argument Generation with 
Discourse-driven Decomposition and Agent Interaction. In Proceedings of the 
International Conference on Natural Language Generation (INLG).
```

Original research repository: https://github.com/Derekkk/LLM4ArgGen

## License

This implementation is provided for research and educational purposes. Please refer to the original paper and repository for licensing information.

## Citation

If you use this implementation in your research, please cite the original paper:

```bibtex
@article{hu2024debate,
  title={Debate-to-Write: A Persona-Driven Multi-Agent Framework for Diverse Argument Generation},
  author={Hu, Zhe and Chan, Hou Pong and Li, Jing and Yin, Yu},
  journal={arXiv preprint arXiv:2406.19643},
  year={2024}
}
```

