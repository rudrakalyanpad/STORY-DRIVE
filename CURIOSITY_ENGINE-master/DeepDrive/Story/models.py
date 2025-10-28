from django.db import models

class StoryState(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    characters = models.JSONField(default=list)
    current_chapter = models.CharField(max_length=100, default='chapter1')
    conversation_history = models.JSONField(default=list)
    scene_data = models.JSONField(default=dict)
    current_choices = models.JSONField(default=list)
    inventory = models.JSONField(default=list)
    difficulty = models.CharField(max_length=50, default='medium')
    hint_counter = models.IntegerField(default=0)
    turn_counter = models.IntegerField(default=0)
    active_challenge = models.TextField(blank=True, null=True)
    last_challenge_result = models.CharField(max_length=50, blank=True, null=True)
    plot_complexity = models.IntegerField(default=1)
    cognitive_focus = models.CharField(max_length=100, default='attention_to_detail')
    cognitive_arc = models.CharField(max_length=100, blank=True, null=True)
    cognitive_arc_turn = models.IntegerField(default=0)
    master_arc_stage = models.IntegerField(default=0)
    master_sequence_name = models.CharField(max_length=100, blank=True, null=True)
    
    def __str__(self):
        return f'{self.user.username} - {self.current_chapter}'
