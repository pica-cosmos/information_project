"""
Main entry point for the AMERICANO argument generation system.
"""

import argparse
import logging
import sys
import json
from pathlib import Path
from datetime import datetime

from config import Config
from llm_service import LLMService, RateLimitedLLMService
from prompt_manager import PromptManager
from argument_generator import ArgumentGenerator
from data_models import ArgumentGenerationException


def setup_logging():
    """Set up logging configuration."""
    logging.basicConfig(
        level=getattr(logging, Config.LOG_LEVEL.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(Config.LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger('americano')


def create_services():
    """Create and initialize all required services."""
    logger = logging.getLogger('americano')
    
    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    
    # Create LLM service
    if Config.REQUESTS_PER_MINUTE > 0:
        llm_service = RateLimitedLLMService(
            api_key=Config.OPENAI_API_KEY,
            model=Config.DEFAULT_MODEL,
            requests_per_minute=Config.REQUESTS_PER_MINUTE
        )
    else:
        llm_service = LLMService(
            api_key=Config.OPENAI_API_KEY,
            model=Config.DEFAULT_MODEL
        )
    
    # Create prompt manager
    prompt_manager = PromptManager(Config.PROMPTS_DIR)
    
    # Create argument generator
    generation_config = Config.get_generation_config()
    argument_generator = ArgumentGenerator(
        llm_service=llm_service,
        prompt_manager=prompt_manager,
        config=generation_config
    )
    
    return llm_service, prompt_manager, argument_generator


def generate_counterargument(proposition: str, output_file: str = None, 
                           verbose: bool = False, auto_save: bool = False) -> dict:
    """
    Generate a counterargument for the given proposition.
    
    Args:
        proposition: The proposition to refute
        output_file: Optional file to save the result
        verbose: Whether to print detailed output
        auto_save: Whether to automatically save to timestamped JSON file
        
    Returns:
        Dictionary containing the generation result
    """
    logger = logging.getLogger('americano')
    
    try:
        # Create services
        llm_service, prompt_manager, argument_generator = create_services()
        
        if verbose:
            print(f"Generating counterargument for: {proposition}")
            print(f"Using model: {llm_service.model}")
            print("=" * 50)
        
        # Generate counterargument
        result = argument_generator.generate_counterargument(proposition)
        
        # Prepare output
        output_data = {
            "proposition": result.proposition,
            "counterargument": {
                "claim": result.components.claim,
                "reasoning": result.components.reasoning,
                "concession": result.components.concession,
                "final_argument": result.components.final_argument
            },
            "metadata": {
                "generation_time": result.generation_time,
                "model": result.metadata.get("model"),
                "claim_candidates": result.components.claim_candidates
            }
        }
        
        # Print results
        if verbose:
            print(f"\n=== COUNTERARGUMENT GENERATED ===")
            print(f"Proposition: {result.proposition}")
            print(f"\nClaim: {result.components.claim}")
            print(f"\nReasoning: {result.components.reasoning}")
            print(f"\nConcession: {result.components.concession}")
            print(f"\nFinal Argument: {result.components.final_argument}")
            print(f"\nGeneration Time: {result.generation_time:.2f} seconds")
            
            if result.components.claim_candidates:
                print(f"\nClaim Candidates ({len(result.components.claim_candidates)}):")
                for i, candidate in enumerate(result.components.claim_candidates, 1):
                    print(f"  {i}. {candidate}")
        
        # Auto-save with timestamp if requested
        if auto_save and not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            # Create safe filename from proposition
            safe_prop = "".join(c for c in proposition if c.isalnum() or c in (' ', '-', '_')).rstrip()
            safe_prop = safe_prop[:50]  # Limit length
            output_file = f"americano_output_{timestamp}_{safe_prop.replace(' ', '_')}.json"
        
        # Save to file if requested or auto-save is enabled
        if output_file:
            output_path = Path(output_file)
            # Ensure file is saved in current directory if no path specified
            if not output_path.is_absolute() and output_path.parent == Path('.'):
                output_path = Path.cwd() / output_file
                
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            if verbose:
                print(f"\nResult saved to: {output_path}")
        
        return output_data
        
    except ArgumentGenerationException as e:
        logger.error(f"Argument generation failed: {e}")
        if verbose:
            print(f"Error: {e}")
        return {"error": str(e)}
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        if verbose:
            print(f"Unexpected error: {e}")
        return {"error": f"Unexpected error: {e}"}


def interactive_mode():
    """Run the system in interactive mode."""
    logger = logging.getLogger('americano')
    
    print("AMERICANO Argument Generation System")
    print("=" * 40)
    print("Enter propositions to generate counterarguments.")
    print("Type 'quit' or 'exit' to stop.")
    print()
    
    while True:
        try:
            proposition = input("Proposition: ").strip()
            
            if proposition.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if not proposition:
                print("Please enter a proposition.")
                continue
            
            print("\nGenerating counterargument...")
            result = generate_counterargument(proposition, verbose=True, auto_save=True)
            
            if "error" in result:
                print(f"Generation failed: {result['error']}")
            
            print("\n" + "=" * 50 + "\n")
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            logger.error(f"Interactive mode error: {e}")
            print(f"Error: {e}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="AMERICANO Argument Generation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --proposition "Voting should be mandatory"
  python main.py --interactive
  python main.py --proposition "Climate change is not real" --output result.json
        """
    )
    
    parser.add_argument(
        "--proposition", "-p",
        type=str,
        help="Proposition to generate counterargument for"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file to save the result (JSON format)"
    )
    
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Run in interactive mode"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print detailed output"
    )
    
    parser.add_argument(
        "--model",
        type=str,
        default=Config.DEFAULT_MODEL,
        help=f"LLM model to use (default: {Config.DEFAULT_MODEL})"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to configuration file (JSON format)"
    )
    
    parser.add_argument(
        "--auto-save",
        action="store_true",
        help="Automatically save output to timestamped JSON file in current directory"
    )
    
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logging()
    logger.info("Starting AMERICANO system")
    
    # Update model if specified
    if args.model != Config.DEFAULT_MODEL:
        Config.DEFAULT_MODEL = args.model
        logger.info(f"Using model: {args.model}")
    
    # Load custom configuration if provided
    if args.config:
        try:
            with open(args.config, 'r') as f:
                custom_config = json.load(f)
            
            # Update Config attributes
            for key, value in custom_config.items():
                if hasattr(Config, key.upper()):
                    setattr(Config, key.upper(), value)
                    logger.info(f"Config updated: {key.upper()} = {value}")
        
        except Exception as e:
            logger.error(f"Failed to load configuration file: {e}")
            sys.exit(1)
    
    # Run in interactive mode
    if args.interactive:
        interactive_mode()
        return
    
    # Generate counterargument for single proposition
    if args.proposition:
        result = generate_counterargument(
            proposition=args.proposition,
            output_file=args.output,
            verbose=args.verbose or not args.output,
            auto_save=args.auto_save
        )
        
        if "error" in result:
            sys.exit(1)
        
        return
    
    # No arguments provided, show help
    parser.print_help()


if __name__ == "__main__":
    main()

