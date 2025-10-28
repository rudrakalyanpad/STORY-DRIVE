from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import StoryState
from Engine.methods import build_socratic_prompt, build_debrief_prompt, progress_cognitive_arc
from Engine.ai import init_model
import json
from Engine.cognitive_arcs import COGNITIVE_ARCS, MASTER_SEQUENCES
from django.http import JsonResponse

@login_required
def story_home(request):
    story_state, created = StoryState.objects.select_related('user').get_or_create(user=request.user)

    if request.method == 'POST':
        user_answer = request.POST.get('answer', '')
        
        history = story_state.conversation_history
        history.append({'role': 'user', 'content': user_answer})

        story_state = progress_cognitive_arc(story_state, MASTER_SEQUENCES, COGNITIVE_ARCS)
        
        prompt = build_socratic_prompt(
            history, story_state.scene_data, story_state.inventory, story_state.characters,
            story_state.difficulty, story_state.turn_counter, story_state.active_challenge,
            story_state.plot_complexity, story_state.cognitive_focus
        )
        
        ai_response = init_model(prompt)
        socratic_hint = None
        challenge = None

        try:
            # Clean up the AI response to extract only the JSON part
            json_start = ai_response.find('{')
            json_end = ai_response.rfind('}')
            if json_start != -1 and json_end != -1:
                json_str = ai_response[json_start:json_end+1]
                response_data = json.loads(json_str)
            else:
                # If no JSON is found, treat the whole response as narrative
                response_data = {'narrative': ai_response, 'choices': []}

            history.append({'role': 'assistant', 'content': response_data.get('narrative', '')})
            
            if new_evidence := response_data.get('new_evidence', []):
                story_state.scene_data['evidence'].extend(new_evidence)
                
            if item_found := response_data.get('item_found', ''):
                story_state.inventory.append(item_found)
                
            if character_update := response_data.get('character_update', {}):
                for char_name, update in character_update.items():
                    for character in story_state.characters:
                        if character['name'] == char_name:
                            character.update(update)
                            break
            
            if response_data.get('story_phase_completed', False) and story_state.master_arc_stage < len(MASTER_SEQUENCES.get(story_state.master_sequence_name, [])) - 1:
                story_state.master_arc_stage += 1

            if challenge := response_data.get('challenge'):
                story_state.active_challenge = challenge
            
            if challenge_result := response_data.get('challenge_result'):
                story_state.last_challenge_result = challenge_result
                if challenge_result in ['success', 'failure']:
                    story_state.active_challenge = None

            socratic_hint = response_data.get('socratic_hint')
            choices = response_data.get('choices', [])

            if socratic_hint:
                story_state.hint_counter += 1

            if (game_state := response_data.get('game_state', 'ongoing')) != 'ongoing':
                story_state.save()
                return JsonResponse({'game_state': game_state})

        except json.JSONDecodeError:
            history.append({'role': 'assistant', 'content': ai_response})

        story_state.turn_counter += 1
        story_state.cognitive_arc_turn += 1

        # Difficulty Adjustment Logic
        if story_state.turn_counter >= 5:
            if story_state.hint_counter >= 3 and story_state.difficulty == 'hard':
                story_state.difficulty = 'medium'
            elif story_state.hint_counter >= 3 and story_state.difficulty == 'medium':
                story_state.difficulty = 'easy'
            elif story_state.hint_counter == 0 and story_state.difficulty == 'easy':
                story_state.difficulty = 'medium'
            elif story_state.hint_counter == 0 and story_state.difficulty == 'medium':
                story_state.difficulty = 'hard'
            story_state.turn_counter = 0
            story_state.hint_counter = 0

        story_state.conversation_history = history
        story_state.save()

        context = {
            'story_state': {
                'difficulty': story_state.difficulty,
                'turn_counter': story_state.turn_counter,
                'hint_counter': story_state.hint_counter,
                'plot_complexity': story_state.plot_complexity,
                'master_sequence_name': story_state.master_sequence_name,
                'master_arc_stage': story_state.master_arc_stage,
                'cognitive_focus': story_state.cognitive_focus,
                'inventory': story_state.inventory,
                'characters': story_state.characters,
                'scene_data': story_state.scene_data,
            },
            'conversation': history,
            'socratic_hint': socratic_hint,
            'challenge': challenge,
            'choices': choices,
        }
        return JsonResponse(context)

    if created:
        # Initial setup for a new story
        story_state.conversation_history = [
            {'role': 'system', 'content': 'The case of the missing masterpiece has begun. You are at the museum.'}
        ]
        
        story_state.scene_data = {
            'location': 'Museum Main Gallery',
            'detailed_description': 'The gallery is eerily quiet. The polished marble floor reflects the dim emergency lighting. A faint scent of almond-scented cleaning solution hangs in the air. Near the empty space on the wall, a tiny, almost invisible scratch marks the floor.',
            'evidence': ['Empty space on the wall where \'The Starry Night\' hung', 'A single red velvet rope cordoning off the area'],
            'characters_present': [],
        }
        story_state.inventory = []
        story_state.characters = {}
        story_state.save()

    context = {
        'story_state': story_state,
        'conversation': story_state.conversation_history
    }

    return render(request, 'story_home.html', context)

def win(request):
    return render(request, 'story/win.html')

def lose(request):
    return render(request, 'story/lose.html')

@login_required
def debrief(request):
    result = request.GET.get('result', 'lose')
    story_state = StoryState.objects.select_related('user').get(user=request.user)
    
    prompt = build_debrief_prompt(story_state, result)
    analysis = init_model(prompt)
    
    context = {
        'result': result,
        'analysis': analysis
    }
    
    return render(request, 'debrief.html', context)


from django.shortcuts import render, redirect
from django.contrib.auth import login
from .forms import CustomUserCreationForm

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('story_home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/register.html', {'form': form})



def get_details(request, item_type, item_name):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Not authenticated'}, status=401)

    try:
        story_state = StoryState.objects.get(user=request.user)
    except StoryState.DoesNotExist:
        return JsonResponse({'error': 'Story state not found'}, status=404)

    # Create a concise context for the AI
    context_narrative = "\n".join([msg['content'] for msg in story_state.conversation_history[-3:]])

    prompt = f"""
# [SYSTEM INSTRUCTION]
Within the context of the following narrative, provide a brief, encyclopedic description for the requested item or character. Focus on details that might be relevant to a detective investigation. Output only the description, with no extra conversational text.

# [NARRATIVE CONTEXT]
{context_narrative}

# [REQUEST]
Provide a description for the {item_type}: "{item_name}".
"""

    description = init_model(prompt)

    return JsonResponse({'description': description})