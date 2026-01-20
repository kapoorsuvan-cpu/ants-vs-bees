"""Ants Vs. SomeBees."""

import random
from ucb import main, interact, trace
from collections import OrderedDict

################
# Core Classes #
################

class Place:
    """A Place holds insects and has an exit to another Place."""
    is_hive = False

    def __init__(self, name, exit=None):
        """Create a Place with the given NAME and EXIT.

        name -- A string; the name of this Place.
        exit -- The Place reached by exiting this Place (may be None).
        """
        self.name = name
        self.exit = exit
        self.bees = []        # A list of Bees
        self.ant = None       # An Ant
        self.entrance = None  # A Place
        # Phase 1: Add an entrance to the exit
        # BEGIN Problem 2
        if self.exit is not None:
            self.exit.entrance = self
        # END Problem 2

    def add_insect(self, insect):
        """Asks the insect to add itself to this place. This method exists so
        that it can be overridden in subclasses.
        """
        insect.add_to(self)

    def remove_insect(self, insect):
        """Asks the insect to remove itself from this place. This method exists so
        that it can be overridden in subclasses.
        """
        insect.remove_from(self)

    def __str__(self):
        return self.name


class Insect:
    """An Insect, the base class of Ant and Bee, has health and a Place."""

    next_id = 0  # Every insect gets a unique id number
    damage = 0
    is_waterproof = False


    def __init__(self, health, place=None):
        """Create an Insect with a health amount and a starting PLACE."""
        self.health = health
        self.full_health = health
        self.place = place

        # assign a unique ID to every insect
        self.id = Insect.next_id
        Insect.next_id += 1

    def reduce_health(self, amount):
        """Reduce health by AMOUNT, and remove the insect from its place if it
        has no health remaining. Decorated in gui.py for GUI support.
        """
        self.health -= amount
        if self.health <= 0:
            self.zero_health_callback()
            if self.place is not None:
                self.place.remove_insect(self)

    def action(self, gamestate):
        """The action performed each turn."""
        pass

    def zero_health_callback(self):
        """
        Called when health reaches 0 or below.
        Decorated in gui.py to support GUI
        """
        pass

    def add_to(self, place):
        self.place = place

    def remove_from(self, place):
        self.place = None

    def __repr__(self):
        cname = type(self).__name__
        return '{0}({1}, {2})'.format(cname, self.health, self.place)


class Ant(Insect):
    """An Ant occupies a place and does work for the colony."""

    implemented = False  # Only implemented Ant classes should be instantiated
    food_cost = 0
    is_container = False

    def __init__(self, health=1):
        super().__init__(health)

    def can_contain(self, other):
        return False

    def store_ant(self, other):
        assert False, "{0} cannot contain an ant".format(self)

    def remove_ant(self, other):
        assert False, "{0} cannot contain an ant".format(self)

    def add_to(self, place):
        if place.ant is None:
            place.ant = self
        else:
            # Check if the ant already in place can contain this new ant.
            if place.ant.can_contain(self):
                place.ant.store_ant(self)
            # Otherwise, if this new ant can contain the ant already present,
            # have it store that ant and become the container.
            elif self.can_contain(place.ant):
                self.store_ant(place.ant)
                place.ant = self
            else:
                assert False, 'Too many ants in {0}'.format(place)
        Insect.add_to(self, place)

    def remove_from(self, place):
        if place.ant is self:
            place.ant = None
        elif place.ant is None:
            assert False, '{0} is not in {1}'.format(self, place)
        else:
            place.ant.remove_ant(self)
        Insect.remove_from(self, place)

    def double(self):
        """Double this ant’s damage, if it has not already been doubled."""
        # BEGIN Problem 12
        "*** YOUR CODE HERE ***"
        if not getattr(self, 'doubled', False):
            self.damage *= 2
            self.doubled = True
        # END Problem 12


class HarvesterAnt(Ant):
    """HarvesterAnt produces 1 additional food per turn for the colony."""
    
    name = 'Harvester'
    implemented = True
    food_cost = 2  # Override food cost to 2

    def action(self, gamestate):
        """Produce 1 additional food for the colony."""
        gamestate.food += 1


class ThrowerAnt(Ant):
    """ThrowerAnt throws a leaf each turn at the nearest Bee in its range."""
    
    name = 'Thrower'
    implemented = True
    food_cost = 3
    damage = 1
    # For a basic ThrowerAnt, allow bees from its own Place onward.
    lower_bound = 0
    upper_bound = float('inf')
    
    def nearest_bee(self):
        """Return a random Bee from the nearest Place (excluding the Hive) whose
        distance (in number of entrance transitions from this ant’s Place) is between
        lower_bound and upper_bound (inclusive).
        """
        current_place = self.place
        distance = 0
        while current_place is not None:
            if (not current_place.is_hive) and current_place.bees:
                if self.lower_bound <= distance <= self.upper_bound:
                    # Use provided random_bee if available; otherwise, fall back on random.choice.
                    if 'random_bee' in globals():
                        return globals()['random_bee'](current_place.bees)
                    else:
                        return random.choice(current_place.bees)
            current_place = current_place.entrance
            distance += 1
        return None

    def throw_at(self, target):
        """Throw a leaf at the target Bee, reducing its health."""
        if target is not None:
            target.reduce_health(self.damage)

    def action(self, gamestate):
        """Throw a leaf at the nearest Bee in range."""
        self.throw_at(self.nearest_bee())


class ShortThrower(ThrowerAnt):
    name = 'Short'
    implemented = True
    food_cost = 2
    lower_bound = 0
    upper_bound = 3


class LongThrower(ThrowerAnt):
    name = 'Long'
    implemented = True
    food_cost = 2
    lower_bound = 5
    upper_bound = float('inf')


class FireAnt(Ant):
    """FireAnt cooks any Bee in its Place when it expires."""

    name = 'Fire'
    implemented = True
    food_cost = 5
    damage = 3  # Reflective damage bonus

    def __init__(self, health=3):
        super().__init__(health)

    def reduce_health(self, amount):
        """Reduce health by AMOUNT and also inflict reflective damage on all bees in the Place."""
        current_place = self.place
        Ant.reduce_health(self, amount)
        extra = self.damage if self.health <= 0 else 0
        total_reflect_damage = amount + extra
        for bee in current_place.bees[:]:
            bee.reduce_health(total_reflect_damage)


# BEGIN Problem 6
class WallAnt(Ant):
    """WallAnt is a stationary ant that only serves as a durable barrier."""
    
    name = 'Wall'
    implemented = True
    food_cost = 4

    def __init__(self, health=4):
        super().__init__(health)
    
    def action(self, gamestate):
        pass
# END Problem 6

# BEGIN Problem 7
class HungryAnt(Ant):
    """HungryAnt consumes a Bee completely, then spends chew_cooldown turns chewing."""
    
    name = 'Hungry'
    implemented = True
    food_cost = 4
    chew_cooldown = 3  # Number of turns to wait after eating
    
    def __init__(self, health=1):
        super().__init__(health)
        self.cooldown = 0
    
    def action(self, gamestate):
        if self.cooldown > 0:
            self.cooldown -= 1
            return
        if self.place is not None and self.place.bees:
            if 'random_bee' in globals():
                bee = globals()['random_bee'](self.place.bees)
            else:
                bee = random.choice(self.place.bees)
            if bee is not None:
                bee.reduce_health(bee.health)
                self.cooldown = HungryAnt.chew_cooldown
# END Problem 7

class ContainerAnt(Ant):
    """
    ContainerAnts can share a Place with one other ant (which they "contain")
    if they are not already full and if the other ant is not itself a container.
    """
    is_container = True

    def __init__(self, health):
        super().__init__(health)
        self.ant_contained = None

    def can_contain(self, other):
        return self.ant_contained is None and not other.is_container

    def store_ant(self, ant):
        self.ant_contained = ant

    def remove_ant(self, ant):
        if self.ant_contained is not ant:
            assert False, "{} does not contain {}".format(self, ant)
        self.ant_contained = None

    # Override remove_from so that when a container is removed from its place,
    # its contained ant is restored as the place’s ant.
    def remove_from(self, place):
        if place.ant is self:
            place.ant = self.ant_contained
            Insect.remove_from(self, place)
        else:
            Ant.remove_from(self, place)

    def action(self, gamestate):
        if self.ant_contained is not None:
            self.ant_contained.action(gamestate)


class ProtectorAnt(ContainerAnt):
    """ProtectorAnt is a ContainerAnt that provides protection and also
    (when not containing another ant) acts like a normal ant.
    """
    name = 'Protector'
    implemented = True
    food_cost = 4

    def __init__(self, health=2):
        super().__init__(health)


# BEGIN Problem 9
class TankAnt(ContainerAnt):
    """TankAnt is a ContainerAnt that not only protects the ant it contains,
    but also deals damage to all bees in its Place each turn.
    """
    name = 'Tank'
    implemented = True
    food_cost = 6
    damage = 1  # Damage dealt to each bee each turn

    def __init__(self, health=2):
        super().__init__(health)

    def action(self, gamestate):
        # Deal damage to each bee in the current Place.
        for bee in self.place.bees[:]:
            bee.reduce_health(self.damage)
        # Then, if there is an ant contained, let it act.
        if self.ant_contained is not None:
            self.ant_contained.action(gamestate)
# END Problem 9


class Water(Place):
    """Water is a place that can only hold waterproof insects."""
    def add_insect(self, insect):
        # BEGIN Problem 10
        "*** YOUR CODE HERE ***"
        super().add_insect(insect)
        # 2. If it isn’t waterproof, drown it immediately:
        if not insect.is_waterproof:
            insect.reduce_health(insect.health)
        # END Problem 10

# BEGIN Problem 11
# The ScubaThrower class
class ScubaThrower(ThrowerAnt):
    """A ThrowerAnt that can go in water."""
    name = 'Scuba'
    implemented = True
    food_cost = 6
    # Make it waterproof so it survives in Water:
    is_waterproof = True
# END Problem 11


class QueenAnt(ThrowerAnt):
    """A ThrowerAnt that also buffs all ants behind her."""
    name = 'Queen'
    implemented = True
    food_cost = 7
    # Queen’s own health remains the default (1).

    def action(self, gamestate):
        # 1. Inspire every ant behind her
        place = self.place.exit
        while place is not None:
            ant = place.ant
            if ant is not None:
                ant.double()
                # If it’s a container, also double its contained ant
                if getattr(ant, 'ant_contained', None):
                    ant.ant_contained.double()
            place = place.exit

        # 2. Then perform a normal ThrowerAnt action (throw leaf)
        super().action(gamestate)

    def reduce_health(self, amount):
        # Use the normal health‐reduction logic…
        super().reduce_health(amount)
        # …but if the queen dies, the ants immediately lose:
        if self.health <= 0:
            ants_lose()


################
# Extra Challenge #
################

class SlowThrower(ThrowerAnt):
    """ThrowerAnt that causes Slow on Bees."""
    name = 'Slow'
    food_cost = 6
    # BEGIN Problem EC 1
    implemented = False   # Change to True to view in the GUI
    # END Problem EC 1

    def throw_at(self, target):
        # BEGIN Problem EC 1
        "*** YOUR CODE HERE ***"
        # END Problem EC 1


class ScaryThrower(ThrowerAnt):
    """ThrowerAnt that intimidates Bees, making them back away instead of advancing."""
    name = 'Scary'
    food_cost = 6
    # BEGIN Problem EC 2
    implemented = False   # Change to True to view in the GUI
    # END Problem EC 2

    def throw_at(self, target):
        # BEGIN Problem EC 2
        "*** YOUR CODE HERE ***"
        # END Problem EC 2


class NinjaAnt(Ant):
    """NinjaAnt does not block the path and damages all bees in its place."""
    name = 'Ninja'
    damage = 1
    food_cost = 5
    # BEGIN Problem EC 3
    implemented = False   # Change to True to view in the GUI
    # END Problem EC 3

    def action(self, gamestate):
        # BEGIN Problem EC 3
        "*** YOUR CODE HERE ***"
        # END Problem EC 3


class LaserAnt(ThrowerAnt):
    """ThrowerAnt that damages all Insects standing in its path."""
    name = 'Laser'
    food_cost = 10
    # BEGIN Problem EC 4
    implemented = False   # Change to True to view in the GUI
    # END Problem EC 4

    def __init__(self, health=1):
        super().__init__(health)
        self.insects_shot = 0

    def insects_in_front(self):
        # BEGIN Problem EC 4
        return {}
        # END Problem EC 4

    def calculate_damage(self, distance):
        # BEGIN Problem EC 4
        return 0
        # END Problem EC 4

    def action(self, gamestate):
        insects_and_distances = self.insects_in_front()
        LaserAnt.play_sound_effect() # laser beam sound effect
        for insect, distance in insects_and_distances.items():
            damage = self.calculate_damage(distance)
            insect.reduce_health(damage)
            if damage:
                self.insects_shot += 1

    @classmethod
    def play_sound_effect(cls):
        """Play laser sound effect. Decorated in gui.py"""
        pass


########
# Bees #
########

class Bee(Insect):
    """A Bee moves from place to place, following exits and stinging ants."""
    name = 'Bee'
    damage = 1
    is_waterproof = True

    def sting(self, ant):
        ant.reduce_health(self.damage)

    def move_to(self, place):
        if self.place is not None:
            self.place.remove_insect(self)
        if place is not None:
            place.add_insect(self)

    def blocked(self):
        # BEGIN Problem EC 3
        return self.place.ant is not None
        # END Problem EC 3

    def action(self, gamestate):
        destination = self.place.exit
        if self.blocked():
            self.sting(self.place.ant)
        elif self.health > 0 and destination is not None:
            self.move_to(destination)

    def add_to(self, place):
        place.bees.append(self)
        super().add_to(place)

    def remove_from(self, place):
        place.bees.remove(self)
        super().remove_from(place)

    def scare(self, length):
        # BEGIN Problem EC 2
        "*** YOUR CODE HERE ***"
        # END Problem EC 2


class Wasp(Bee):
    """Class of Bee that has higher damage."""
    name = 'Wasp'
    damage = 2


class Boss(Wasp):
    """The leader of the bees. Damage to the boss by any attack is capped."""
    name = 'Boss'
    damage_cap = 8

    def reduce_health(self, amount):
        super().reduce_health(min(amount, self.damage_cap))

    @classmethod
    def play_sound_effect(cls):
        pass


class Hive(Place):
    """The Place from which the Bees launch their assault.
    
    assault_plan -- An AssaultPlan; when & where bees enter the colony.
    """
    is_hive = True

    def __init__(self, assault_plan):
        self.name = 'Hive'
        self.assault_plan = assault_plan
        self.bees = []
        for bee in assault_plan.all_bees():
            self.add_insect(bee)
        self.entrance = None
        self.ant = None
        self.exit = None

    def strategy(self, gamestate):
        exits = [p for p in gamestate.places.values() if p.entrance is self]
        for bee in self.assault_plan.get(gamestate.time, []):
            if Boss in bee.__class__.__mro__:
                Boss.play_sound_effect()
                GameState.display_notification('Boss Bee is Here!')
            bee.move_to(random.choice(exits))
            gamestate.active_bees.append(bee)


###################
# Game Components #
###################

class GameState:
    """An ant collective that manages global game state and simulates time."""
    def __init__(self, beehive, ant_types, create_places, dimensions, food=2):
        self.time = 0
        self.food = food
        self.beehive = beehive
        self.ant_types = OrderedDict((a.name, a) for a in ant_types)
        self.dimensions = dimensions
        self.active_bees = []
        self.configure(beehive, create_places)

    def configure(self, beehive, create_places):
        self.base = AntHomeBase('Ant Home Base')
        self.places = OrderedDict()
        self.bee_entrances = []
        def register_place(place, is_bee_entrance):
            self.places[place.name] = place
            if is_bee_entrance:
                place.entrance = beehive
                self.bee_entrances.append(place)
        register_place(self.beehive, False)
        create_places(self.base, register_place, self.dimensions[0], self.dimensions[1])

    def ants_take_actions(self):
        for ant in self.ants:
            if ant.health > 0:
                ant.action(self)

    def bees_take_actions(self, num_bees):
        for bee in self.active_bees[:]:
            if bee.health > 0:
                bee.action(self)
            if bee.health <= 0:
                num_bees -= 1
                self.active_bees.remove(bee)
        if num_bees == 0:
            GameState.play_win_sound()
            raise AntsWinException()
        return num_bees

    def simulate(self):
        num_bees = len(self.bees)
        try:
            while True:
                self.beehive.strategy(self)
                yield None
                self.ants_take_actions()
                self.time += 1
                yield None
                num_bees = self.bees_take_actions(num_bees)
        except AntsWinException:
            print('All bees are vanquished. You win!')
            yield True
        except AntsLoseException:
            print('The bees reached homebase or the queen ant queen has perished. Please try again :(')
            yield False

    def deploy_ant(self, place_name, ant_type_name):
        ant_type = self.ant_types[ant_type_name]
        if ant_type.food_cost > self.food:
            message = f'Not enough food!'
            print(message)
            GameState.display_notification(message)
        else:
            ant = ant_type()
            self.places[place_name].add_insect(ant)
            self.food -= ant.food_cost
            return ant

    def remove_ant(self, place_name):
        place = self.places[place_name]
        if place.ant is not None:
            place.remove_insect(place.ant)

    def display_notification(message):
        pass

    @classmethod
    def play_win_sound(cls):
        pass

    @property
    def ants(self):
        return [p.ant for p in self.places.values() if p.ant is not None]

    @property
    def bees(self):
        return [b for p in self.places.values() for b in p.bees]

    @property
    def insects(self):
        return self.ants + self.bees

    def __str__(self):
        status = ' (Food: {0}, Time: {1})'.format(self.food, self.time)
        return str([str(i) for i in self.ants + self.bees]) + status


class AntHomeBase(Place):
    """AntHomeBase at the end of the tunnel, where the queen normally resides."""
    def add_insect(self, insect):
        assert isinstance(insect, Bee), 'Cannot add {0} to AntHomeBase'
        raise AntsLoseException()


def ants_win():
    raise AntsWinException()


def ants_lose():
    raise AntsLoseException()


def ant_types():
    all_ant_types = []
    new_types = [Ant]
    while new_types:
        new_types = [t for c in new_types for t in c.__subclasses__()]
        all_ant_types.extend(new_types)
    return [t for t in all_ant_types if t.implemented]


def bee_types():
    all_bee_types = []
    new_types = [Bee]
    while new_types:
        new_types = [t for c in new_types for t in c.__subclasses__()]
        all_bee_types.extend(new_types)
    return all_bee_types


class GameOverException(Exception):
    pass


class AntsWinException(GameOverException):
    pass


class AntsLoseException(GameOverException):
    pass


###########
# Layouts #
###########

def wet_layout(queen, register_place, tunnels=3, length=9, moat_frequency=3):
    for tunnel in range(tunnels):
        exit = queen
        for step in range(length):
            if moat_frequency != 0 and (step + 1) % moat_frequency == 0:
                exit = Water('water_{0}_{1}'.format(tunnel, step), exit)
            else:
                exit = Place('tunnel_{0}_{1}'.format(tunnel, step), exit)
            register_place(exit, step == length - 1)


def dry_layout(queen, register_place, tunnels=3, length=9):
    wet_layout(queen, register_place, tunnels, length, 0)


#################
# Assault Plans #
#################

class AssaultPlan(dict):
    def add_wave(self, bee_type, bee_health, time, count):
        bees = [bee_type(bee_health) for _ in range(count)]
        self.setdefault(time, []).extend(bees)
        return self

    def all_bees(self):
        return [bee for wave in self.values() for bee in wave]
