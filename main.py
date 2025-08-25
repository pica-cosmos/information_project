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
from multi_agent_generator import MultiAgentArgumentGenerator
from output_manager import MultiAgentOutputManager
from synthesis_manager import SynthesisManager
from evaluation_manager import EvaluationManager
from dual_run_manager import DualRunManager
from dual_evaluation_manager import DualEvaluationManager
from batch_evaluator import BatchEvaluator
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


def _execute_dual_run_mode(proposition: str, num_agents: int, verbose: bool, 
                          run_evaluation: bool, llm_service, prompt_manager) -> dict:
    """
    Execute dual run mode for diversity evaluation.
    
    Args:
        proposition: The proposition to refute
        num_agents: Number of AI agents to use
        verbose: Whether to print detailed output
        run_evaluation: Whether to run evaluation
        llm_service: LLM service instance
        prompt_manager: Prompt manager instance
        
    Returns:
        Dictionary containing dual run results
    """
    logger = logging.getLogger('americano')
    
    if verbose:
        print(f"=== DUAL RUN MODE FOR DIVERSITY EVALUATION ===")
        print(f"Proposition: {proposition}")
        print(f"Number of agents: {num_agents}")
        print("Running the complete process twice...")
        print("=" * 70)
    
    # Create dual run manager
    dual_run_manager = DualRunManager(llm_service, prompt_manager)
    
    # Execute dual runs
    first_run, second_run = dual_run_manager.execute_dual_runs(proposition, num_agents)
    
    if verbose:
        print(f"\nFirst run completed in {first_run['execution_time']:.2f} seconds")
        print(f"Second run completed in {second_run['execution_time']:.2f} seconds")
        print(f"Total execution time: {first_run['execution_time'] + second_run['execution_time']:.2f} seconds")
    
    # Save dual run results
    first_path, second_path = dual_run_manager.save_dual_results(first_run, second_run, proposition)
    
    if verbose:
        print(f"\nDual run results saved:")
        print(f"First run: {first_path}")
        print(f"Second run: {second_path}")
    
    # Run evaluation if requested
    if run_evaluation:
        if verbose:
            print(f"\n=== DUAL RUN EVALUATION ===")
            print("Calculating diversity between runs and averaging other metrics...")
        
        try:
            dual_evaluation_manager = DualEvaluationManager()
            evaluation_path = dual_evaluation_manager.evaluate_and_save(
                first_run, second_run, proposition, "dual_evaluation.json"
            )
            if verbose:
                print(f"Dual evaluation completed and saved to: {evaluation_path}")
        except Exception as e:
            if verbose:
                print(f"Dual evaluation failed: {e}")
            logger.warning(f"Dual evaluation process failed: {e}")
    
    # Return summary of dual run results
    return {
        "mode": "dual_run",
        "proposition": proposition,
        "num_agents": num_agents,
        "dual_run_summary": {
            "first_run_execution_time": first_run["execution_time"],
            "second_run_execution_time": second_run["execution_time"],
            "total_execution_time": first_run["execution_time"] + second_run["execution_time"],
            "average_execution_time": (first_run["execution_time"] + second_run["execution_time"]) / 2,
            "first_run_file": str(first_path),
            "second_run_file": str(second_path)
        },
        "evaluation_completed": run_evaluation
    }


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


def generate_multi_agent_arguments(proposition: str, num_agents: int = 5, output_file: str = None,
                                  verbose: bool = False, auto_save: bool = False, save_summary: bool = False,
                                  run_synthesis: bool = True, run_evaluation: bool = True, dual_run: bool = False) -> dict:
    """
    Generate counterarguments using multiple AI agents with different personas.
    
    Args:
        proposition: The proposition to refute
        num_agents: Number of AI agents (personas) to use
        output_file: Optional file to save the result
        verbose: Whether to print detailed output
        auto_save: Whether to automatically save to timestamped JSON file
        save_summary: Whether to save a human-readable summary report
        run_synthesis: Whether to run synthesis process after generation
        run_evaluation: Whether to run evaluation of synthesis results
        dual_run: Whether to run the process twice for diversity evaluation
        
    Returns:
        Dictionary containing the generation result
    """
    logger = logging.getLogger('americano')
    
    try:
        # Create services
        llm_service, prompt_manager, _ = create_services()
        
        # Handle dual run mode
        if dual_run:
            return _execute_dual_run_mode(proposition, num_agents, verbose, run_evaluation, 
                                        llm_service, prompt_manager)
        
        # Create multi-agent generator
        generation_config = Config.get_generation_config()
        multi_agent_generator = MultiAgentArgumentGenerator(
            llm_service=llm_service,
            prompt_manager=prompt_manager,
            config=generation_config,
            num_agents=num_agents
        )
        
        if verbose:
            print(f"Generating counterarguments with {num_agents} AI agents for: {proposition}")
            print(f"Using model: {llm_service.model}")
            print("=" * 70)
        
        # Generate multi-agent arguments
        result = multi_agent_generator.generate_multi_agent_arguments(proposition)
        
        if verbose:
            print(f"\n=== MULTI-AGENT COUNTERARGUMENT ANALYSIS ===")
            print(f"Proposition: {result['proposition']}")
            print(f"Number of Agents: {result['num_agents']}")
            print(f"Generation Time: {result['generation_time']:.2f} seconds")
            print("\n" + "=" * 70)
            
            # Display each agent's result
            for i, agent_result in enumerate(result['agent_arguments'], 1):
                persona = agent_result['persona']
                print(f"\n--- Agent {i}: {persona.get('name', 'Unknown')} ---")
                print(f"Background: {persona.get('description', 'N/A')[:100]}...")
                
                if agent_result.get('argument'):
                    arg = agent_result['argument']
                    print(f"Main Claim: {arg.get('claim', 'N/A')}")
                    print(f"Word Count: {arg.get('word_count', 0)}")
                    print(f"Generation Time: {agent_result.get('generation_time', 0):.2f}s")
                    
                    if verbose and arg.get('final_argument'):
                        print(f"\nFull Report Preview:")
                        preview = arg['final_argument'][:200] + "..." if len(arg['final_argument']) > 200 else arg['final_argument']
                        print(preview)
                else:
                    print(f"Status: Generation failed - {agent_result.get('error', 'Unknown error')}")
        
        # Save outputs
        output_manager = MultiAgentOutputManager()
        formatted_result = output_manager.format_multi_agent_result(result)
        
        # Always save result_generation.json to results directory
        results_dir = Path("results")
        results_dir.mkdir(exist_ok=True)
        generation_output_path = results_dir / "result_generation.json"
        
        with open(generation_output_path, 'w', encoding='utf-8') as f:
            json.dump(formatted_result, f, indent=2, ensure_ascii=False)
        
        if verbose:
            print(f"\nJSON result saved to: {generation_output_path}")
        
        # Save additional output if specified
        if output_file and output_file != "result.json":
            saved_path = output_manager.save_to_json(result, output_file, auto_save)
            if verbose:
                print(f"Additional result saved to: {saved_path}")
        elif auto_save:
            saved_path = output_manager.save_to_json(result, None, auto_save)
            if verbose:
                print(f"Auto-saved result to: {saved_path}")
        
        # Run synthesis process if requested
        if run_synthesis:
            if verbose:
                print(f"\n=== STARTING SYNTHESIS PROCESS ===")
                print("Step 1: Generating initial synthesis report...")
            
            synthesis_manager = SynthesisManager(llm_service, prompt_manager)
            synthesis_result = synthesis_manager.synthesize_reports(result)
            
            if verbose:
                print("Step 2: Generating critiques from each persona...")
                print("Step 3: Generating final revised synthesis...")
                print("Synthesis process completed")
            
            # Save synthesis result
            synthesis_path = synthesis_manager.save_synthesis_result(synthesis_result)
            if verbose:
                print(f"Synthesis result saved to: {synthesis_path}")
            
            # Run evaluation if requested
            if run_evaluation:
                if verbose:
                    print(f"\n=== STARTING EVALUATION PROCESS ===")
                    print("Evaluating synthesis results and individual arguments...")
                
                try:
                    evaluation_manager = EvaluationManager()
                    measurements_path = evaluation_manager.evaluate_and_save(
                        synthesis_result, result
                    )
                    if verbose:
                        print(f"Evaluation completed and saved to: {measurements_path}")
                except Exception as e:
                    if verbose:
                        print(f"Evaluation failed: {e}")
                    logger.warning(f"Evaluation process failed: {e}")
        
        # Return formatted result for API compatibility
        return output_manager.format_multi_agent_result(result)
        
    except ArgumentGenerationException as e:
        logger.error(f"Multi-agent argument generation failed: {e}")
        if verbose:
            print(f"Error: {e}")
        return {"error": str(e)}
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        if verbose:
            print(f"Unexpected error: {e}")
        return {"error": f"Unexpected error: {e}"}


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
            
            print("\nGenerating counterarguments with multiple AI agents...")
            result = generate_multi_agent_arguments(proposition, num_agents=5, verbose=True, auto_save=False, save_summary=True, run_synthesis=True, run_evaluation=True)
            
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
  # Single agent mode (original)
  python main.py --proposition "Voting should be mandatory"
  python main.py --proposition "Climate change is not real" --output result.json
  
  # Multi-agent mode (5 AI personas)
  python main.py --multi-agent --proposition "Voting should be mandatory"
  python main.py -m --proposition "Social media should be regulated" --save-summary
  python main.py -m -n 3 --proposition "Remote work is better" --auto-save
  python main.py -m --proposition "AI should be regulated" --no-synthesis
  python main.py -m --proposition "Climate change is urgent" --no-evaluation
  python main.py -m --proposition "Social media harms society" --dual-run
  
  # Batch evaluation mode (50 propositions, averaged scores only)
  python main.py --batch-evaluation
  
  # Interactive mode
  python main.py --interactive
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
    
    parser.add_argument(
        "--multi-agent", "-m",
        action="store_true",
        help="Use multi-agent mode with multiple AI personas (default: single agent)"
    )
    
    parser.add_argument(
        "--num-agents", "-n",
        type=int,
        default=5,
        help="Number of AI agents to use in multi-agent mode (default: 5)"
    )
    
    parser.add_argument(
        "--save-summary",
        action="store_true",
        help="Save a human-readable summary report in addition to JSON"
    )
    
    parser.add_argument(
        "--no-synthesis",
        action="store_true",
        help="Skip synthesis process and only generate individual agent reports"
    )
    
    parser.add_argument(
        "--no-evaluation",
        action="store_true",
        help="Skip evaluation process of synthesis results"
    )
    
    parser.add_argument(
        "--dual-run",
        action="store_true", 
        help="Run the complete process twice for diversity evaluation between runs"
    )
    
    parser.add_argument(
        "--batch-evaluation",
        action="store_true", 
        help="Run batch evaluation on 50 propositions and output only averaged scores"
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
    
    # Run batch evaluation mode
    if args.batch_evaluation:
        logger.info("Starting batch evaluation mode")
        try:
            batch_evaluator = BatchEvaluator()
            output_path = batch_evaluator.run_and_save(
                propositions_file="propositions.json",
                num_agents=5,
                output_file="batch_evaluation_results.json"
            )
            print(f"Batch evaluation completed. Results saved to: {output_path}")
        except Exception as e:
            logger.error(f"Batch evaluation failed: {e}")
            print(f"Batch evaluation failed: {e}")
            sys.exit(1)
        return
    
    # Generate counterargument for single proposition
    if args.proposition:
        if args.multi_agent:
            # Multi-agent mode
            result = generate_multi_agent_arguments(
                proposition=args.proposition,
                num_agents=args.num_agents,
                output_file=args.output,
                verbose=args.verbose or not args.output,
                auto_save=args.auto_save,
                save_summary=args.save_summary,
                run_synthesis=not args.no_synthesis,
                run_evaluation=not args.no_evaluation,
                dual_run=args.dual_run
            )
        else:
            # Single agent mode (original functionality)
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

