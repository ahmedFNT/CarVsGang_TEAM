#include "TextureBuilder.h"
#include "Model_3DS.h"
#include "GLTexture.h"
#include <glut.h>
#include <glew.h>
#include <math.h>
#include <iostream>
#include <string>
#include <stdlib.h>
#include <time.h>
#include <Windows.h>
#include <Mmsystem.h>
#include <mciapi.h>
#include <playsoundapi.h>
#include<chrono>
#include<thread>
#include <stdio.h>
#include <random>
#include <vector>
#include <tuple>
#include <windows.h>
//#include <SFML/Audio.hpp>


#define NOMINMAX
#include <algorithm>



using namespace std;
#define GLUT_KEY_ESCAPE 27
#define DEG2RAD(a) (a * 0.0174532925)



//sf::SoundBuffer gamewinBuffer;
//sf::Sound gamewin;
//
//sf::SoundBuffer gameloseBuffer;
//sf::Sound gamelose;
//
//sf::SoundBuffer transitionBuffer;
//sf::Sound transition;
//
//sf::SoundBuffer powerupBuffer;
//sf::Sound powerup;
//
//sf::SoundBuffer obstacleBuffer;
//sf::Sound obstacle;
//
//
//
//bool gameLostSoundPlayed = false;
//bool gamewinsoundplayed = false;




void setupLights() {
	glEnable(GL_LIGHTING);

	// Light source for environment 1
	glEnable(GL_LIGHT0);
	GLfloat light0_position[] = { 0.0, 0.0, 0.0, 1.0 }; // Position of light 0
	GLfloat light0_ambient[] = { 0.6, 0.6, 0.6, 1.0 };
	GLfloat light0_diffuse[] = { 0.8, 0.8, 0.8, 1.0 };
	GLfloat light0_specular[] = { 1.0, 1.0, 1.0, 1.0 };
	glLightfv(GL_LIGHT0, GL_POSITION, light0_position);
	glLightfv(GL_LIGHT0, GL_AMBIENT, light0_ambient);
	glLightfv(GL_LIGHT0, GL_DIFFUSE, light0_diffuse);
	glLightfv(GL_LIGHT0, GL_SPECULAR, light0_specular);

	
}

void init() {
	// Other initialization code
	setupLights();
}

void setupCamera();
void drawPlayer(double x, double y, double z, double rotation);
void setUpSecondLevel();
void setUpFirstLevel();
//================================================================================================//
int WIDTH = GetSystemMetrics(SM_CXSCREEN);
int HEIGHT = GetSystemMetrics(SM_CYSCREEN);

bool level1Passed = false;
bool bulletHitTarget = false;
bool collectedBullet = false;
bool collectedCoin = false;
bool displayRing = false;
float ringRotation = 0.0f;
int hitlevel1 = 0;
int preX = 1919 / 2, preY = 1079 / 2;
bool gameReady = false;
int level = 1;
GLuint tex;
GLuint tex1;
char title[] = "3D Model Loader Sample";
int silverCoins = 0;
int goldCoins = 0;
bool hasRed = false;
bool hasBlue = false;
bool win = false;
bool lose = false;
float scaleTarget = 0.1;
// 3D Projection Options
GLdouble fovy = 45.0;
GLdouble aspectRatio = (GLdouble)WIDTH / (GLdouble)HEIGHT;
GLdouble zNear = 0.1;
GLdouble zFar = 200;
int realtime = 5;
float rotation = 0.0f;
// Model Variables

Model_3DS model_1;

Model_3DS model_power;
Model_3DS model_target;
Model_3DS building;
Model_3DS building2;

Model_3DS car;
Model_3DS newhouse;
Model_3DS lamp;
Model_3DS nitro;


//envioment 2
Model_3DS model_house;
Model_3DS model_tree;
Model_3DS model_tree1;
Model_3DS model_bush;
Model_3DS model_Bigbush;
Model_3DS fuel;

Model_3DS model_CJ;
// Textures
GLTexture tex_ground;
GLTexture leve12Ground;
GLTexture tex_box;
GLTexture tex_icecube;
GLTexture doorTex2;
GLTexture tex_bush;


int numtargets = 0;

bool allGangMembersDefeated = false;


bool transitioningToLevel2 = false;
std::chrono::time_point<std::chrono::high_resolution_clock> transitionStartTime;


//================================================================================================//
void addText(float x, float y, void* font, vector<char> vec) {//used to display text on screen
	glPushMatrix();
	glRasterPos2f(x, y);

	for (auto i = vec.begin(); i < vec.end(); i++) {
		glutBitmapCharacter(font, *i);
	}
	glPopMatrix();
}


void drawBitmapText(string s, float x, float y, float z) {
	glRasterPos3f(x, y, z);
	for (int i = 0; i < s.length(); i++) {
		glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, s.at(i));
	}
}

class Vector
{
public:
	GLdouble x, y, z;
	Vector() {}
	Vector(GLdouble _x, GLdouble _y, GLdouble _z) : x(_x), y(_y), z(_z) {}
	void operator +=(float value)
	{
		x += value;
		y += value;
		z += value;
	}
	void operator /=(float value)
	{
		x /= value;
		y /= value;
		z /= value;
	}
	void operator -=(Vector v) {
		x -= v.x;
		y -= v.y;
		z -= v.z;
	}
	Vector operator -(Vector v) {
		return Vector(x - v.x, y - v.y, z - v.z);
	}
	Vector operator +(Vector v) {
		return Vector(x + v.x, y + v.y, z + v.z);
	}
	void operator +=(Vector v) {
		x += v.x;
		y += v.y;
		z += v.z;
	}
	Vector operator*(float value) {
		return Vector(x * value, y * value, z * value);
	}
	Vector operator/(float value) {
		return Vector(x / value, y / value, z / value);
	}
	Vector operator *(Vector v) {//cross multiplication
		return Vector(y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x);
	}
	string toString() {
		return to_string(x) + " " + to_string(y) + " " + to_string(z);
	}
};
Vector unitVector(Vector b) {
	Vector unitVector = b / (sqrt(b.x * b.x + b.y * b.y + b.z * b.z));
	return unitVector;
}
double magnitude(Vector v) {
	return sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
}
double dotProduct(Vector a, Vector b) {
	return a.x * b.x + a.y * b.y + a.z * b.z;
}
double rotation_angle(Vector a, Vector b) {
	// the angle between two vectors is to get the cos inverse of the dot product diviede by the magnitudes of the vectors
	return DEG2RAD(acos(dotProduct(a, b) / (magnitude(a) * magnitude(b))));
}

GLdouble square(GLdouble num) {
	return num * num;
}
GLdouble getDistanceFromCenter(GLdouble x, GLdouble y, GLdouble z, Vector v2) {
	return (square(x - v2.x) + square(y - v2.y) + square(z - v2.z));
}

class Camera {
public:
	Vector Eye, At, Up;

	Camera(float EyeX = 7.6f, float EyeY = 2.35f, float EyeZ = 0.0f, float AtX = 0.0f, float AtY = 0.0f, float AtZ = 0.0f, float UpX = 0.0f, float UpY = 1.0f, float UpZ = 0.0f) {
		Eye = Vector(EyeX, EyeY, EyeZ);
		At = Vector(AtX, AtY, AtZ);
		Up = Vector(UpX, UpY, UpZ);
	}

	void moveX(float d) {
		Vector right = unitVector(Up * (At - Eye));
		right.y = 0;
		Eye = Eye + right * d;
		At = At + right * d;
	}

	void moveY(float d) {
		At.y += d;
		if (At.y > 5) At.y = 5;
		else if (At.y < -2) At.y = -2;


	}
	void moveZ(float d) {
		Vector view = unitVector(At - Eye);
		view.y = 0;
		Eye = Eye + view * d;
		At = At + view * d;
	}

	void rotateX(float a) {
		Vector view = unitVector(At - Eye);
		Vector right = unitVector(Up * (view));
		view = view * cos(DEG2RAD(a)) + Up * sin(DEG2RAD(a));
		Up = view * (right);
		At = Eye + view;
	}
	void rotateY(float a) {
		At = Eye + unitVector(At - Eye) * cos(DEG2RAD(a)) + unitVector(Up * (unitVector(At - Eye))) * sin(DEG2RAD(a));

	}
	void look() {
		gluLookAt(
			Eye.x, Eye.y, Eye.z,
			At.x, At.y, At.z,
			Up.x, Up.y, Up.z
		);
	}


};
Camera cam;

std::chrono::steady_clock::time_point ringStartTime;


// Modify the structure of Trees
struct Tree {
	GLdouble x, z, radius;
};

// List of trees in the level with positions and radius
Tree trees[] = {
	{ 25, 30, 1.5 }, { -30, -30, 1.5 }, { -30, 21, 1.5 }, { 30, -30, 1.5 },
	{ 5, -30, 1.5 }, { 30, 0, 1.5 }, { 0, 25, 1.5 }, { -30, 0, 1.5 },
	{ 7, 8, 1.5 }, { -7, 8, 1.5 }, { 10, -8, 1.5 }, { -15, -16, 1.5 }
};
// Modify the structure of Bushes
struct Bush {
	GLdouble x, z, radius;
	bool isActive;  // To track if the bush is still active
};
// List of bushes with positions, radius, and activation state
Bush bushes[10] = {
	{ 16, 7, 1.5, true },  // Bush 1
	{ -16, 7, 1.5, true }, // Bush 2
	{ 16, -7, 1.5, true },   // Bush 3
	{ -16, -7, 1.5, true },  // Bush 4

	{ -25, 22, 1.5, true }, // New Bush 5 (Randomized)
	{ 22, -20, 1.5, true }, // New Bush 6 (Randomized)
	{ 10, -17, 1.5, true }, // New Bush 7 (Randomized)
	{ -8, 18, 1.5, true },  // New Bush 8 (Randomized)
	{ 13, 16, 1.5, true },  // New Bush 9 (Randomized)
	{ -7, -18, 1.5, true }  // New Bush 10 (Randomized)
};

struct BigBush {
		GLdouble x, z, radius;
	};

	BigBush bigBushes[2] = {
		{ -3.5, -1.2, 3 },
		{ -9, -12.3, 3 } //
	};


struct FuelCan {
	GLdouble x, z, radius;
	bool isActive;  // To track whether the fuel can is still active or has been collected
};

FuelCan fuelCans[] = {
	{ -17, 17, 1.5, true }, // First fuel can
	{ 17, -17, 1.5, true }  // Second fuel can
};
// Boost related variables
bool isBoostActive = false;
GLdouble boostedSpeed = 0.5;  // Speed when boost is active
std::chrono::steady_clock::time_point boostStartTime;
GLdouble rotAngle = 0.0;





void renderText(float x, float y, const char* text) {
	glRasterPos2f(x, y);
	for (const char* c = text; *c != '\0'; c++) {
		glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, *c);
	}
}

void showGameWonScreen() {
	glDisable(GL_LIGHTING);
	glDisable(GL_DEPTH_TEST);

	glClearColor(0.0f, 0.6f, 0.0f, 1.0f);
	glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

	glMatrixMode(GL_PROJECTION);
	glPushMatrix();
	glLoadIdentity();
	gluOrtho2D(0, WIDTH, 0, HEIGHT);

	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();

	glColor3f(1.0f, 1.0f, 1.0f);  // Set text color to white
	renderText(WIDTH / 2 - 100, HEIGHT / 2, "GAME WON!");

	glMatrixMode(GL_PROJECTION);
	glPopMatrix();

	glEnable(GL_LIGHTING);
	glEnable(GL_DEPTH_TEST);
}

void showTransitionScreen() {
	glDisable(GL_LIGHTING);
	glDisable(GL_DEPTH_TEST);

	glClearColor(0.0f, 0.6f, 0.0f, 1.0f);
	glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

	glMatrixMode(GL_PROJECTION);
	glPushMatrix();
	glLoadIdentity();
	gluOrtho2D(0, WIDTH, 0, HEIGHT);

	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();

	glColor3f(1.0f, 1.0f, 1.0f);  // Set text color to white
	renderText(WIDTH / 2 - 100, HEIGHT / 2, "Now to level 2!");

	glMatrixMode(GL_PROJECTION);
	glPopMatrix();

	glEnable(GL_LIGHTING);
	glEnable(GL_DEPTH_TEST);
}
void showGameLostScreen() {

	glDisable(GL_LIGHTING);
	glDisable(GL_DEPTH_TEST);

	glClearColor(0.6f, 0.0f, 0.0f, 1.0f);
	glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

	glMatrixMode(GL_PROJECTION);
	glPushMatrix();
	glLoadIdentity();
	gluOrtho2D(0, WIDTH, 0, HEIGHT);

	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();

	glColor3f(1.0f, 1.0f, 1.0f);  // Set text color to white
	renderText(WIDTH / 2 - 100, HEIGHT / 2, "GAME LOST!");

	glMatrixMode(GL_PROJECTION);
	glPopMatrix();


	glEnable(GL_LIGHTING);
	glEnable(GL_DEPTH_TEST);
}







class GangMember {
public:
	GLdouble x, z;
	bool isActive;
	int collisionState;
	float rotationAngle;
	Vector collisionDirection;
	std::chrono::steady_clock::time_point collisionTime;

	GangMember(GLdouble _x, GLdouble _z)
		: x(_x), z(_z), isActive(true), collisionState(0), rotationAngle(0), collisionDirection(0, 0, 0) {}

	void draw() {
		if (isActive) {
			glPushMatrix();
			glTranslated(x, 0, z);

			if (collisionState > 0) {
				// Move back based on collision direction
				glTranslated(
					collisionDirection.x * 3,
					0,
					collisionDirection.z * 3
				);

				// Rotate to fall down
				glRotatef(rotationAngle, collisionDirection.z, 0, collisionDirection.x);
			}

			glScaled(0.05, 0.05, 0.05);
			glRotatef(90, 1, 0, 0);
			model_CJ.Draw();
			glPopMatrix();
		}
	}

	void handleCollision(const Vector& playerPosition) {
		if (collisionState == 0) {
			collisionState = 1;
			collisionTime = std::chrono::steady_clock::now();

			// Calculate collision direction
			collisionDirection = Vector(x - playerPosition.x, 0, z - playerPosition.z);
			collisionDirection = unitVector(collisionDirection);
		}
	}

	void update() {
		if (collisionState > 0) {
			auto currentTime = std::chrono::steady_clock::now();
			auto elapsedTime = std::chrono::duration_cast<std::chrono::milliseconds>(currentTime - collisionTime).count();

			if (elapsedTime < 1000) {
				// During the first second, rotate the character
				rotationAngle = (elapsedTime / 1000.0f) * 90.0f;
			}
			else if (elapsedTime >= 1000) {
				// After 1 second, make the character disappear
				isActive = false;
			}
		}
	}
};




class Player
{
public:
	GLdouble x, y, z, r;
	GLdouble speed = 0.0;
	GLdouble topspeed = 0.45;
	GLdouble maxSpeed = 0.31; // Increased from 0.2
	GLdouble acceleration = 0.01; // Increased from 0.01
	GLdouble deceleration = 0.01; // Increased from 0.02
	GLdouble turnSpeed = 5.0; // Increased from 2.0

	Camera camera;
	bool isFirstPerson = true;
	std::vector<GangMember> gangMembers;
	

	Player(GLdouble _x, GLdouble _y, GLdouble _z, GLdouble _r) {
		x = _x;
		y = _y;
		z = _z;
		r = _r;
	}

	bool isCollidingWithHouse() {
		// Define the house boundaries (adjust as needed based on your house model)

		GLdouble houseMinX = -13, houseMaxX = 2.5; // Example X boundaries of the house   X os the front and back og houise
		GLdouble houseMinZ = -12.5, houseMaxZ = 1.5; // Example Z boundaries of the house   Z is the left and right of the house that has doors
        
		// Check if player's position is within the house boundaries
		if (x >= houseMinX && x <= houseMaxX && z >= houseMinZ && z <= houseMaxZ) {
			return true; // Player is inside the house
		}
		return false;
	}
	void handleHouseCollision() {
		// Stop movement
		speed = 0;

		// Optionally, adjust position slightly to avoid getting stuck inside the house
		GLdouble adjustment = 0.1; // Adjust the distance to move back after collision

		// Based on the player's direction, move them slightly away from the house
		x -= adjustment * cos(DEG2RAD(-r));
		z -= adjustment * sin(DEG2RAD(-r));
	}
	// New method to check if the player collides with any tree
	bool isCollidingWithTrees() {
		// Define tree positions and radii
		

		// Check if player's position is within any of the tree's collision radius
		for (auto& tree : trees) {
			GLdouble distance = sqrt(pow(x - tree.x, 2) + pow(z - tree.z, 2));
			if (distance < tree.radius) {
				return true;  // Player is colliding with a tree
			}
		}
		return false;
	}
	void handleTreeCollision() {
		// Stop movement and handle the tree collision
		speed = 0;

		// Optionally, adjust position slightly to avoid getting stuck inside the tree
		GLdouble adjustment = 0.1; // Adjust the distance to move back after collision

		// Move player away from the tree
		x -= adjustment * cos(DEG2RAD(-r));
		z -= adjustment * sin(DEG2RAD(-r));
	}
	
	// Check if player is colliding with any bush
	bool isCollidingWithBushes() {
		for (auto& bush : bushes) {
			if (bush.isActive) {  // Only check active bushes
				GLdouble distance = sqrt(pow(x - bush.x, 2) + pow(z - bush.z, 2));
				if (distance < bush.radius) {
					return true;  // Player is colliding with a bush
				}
			}
		}
		return false;
	}

	// Handle the bush collision
	// Handle collision with bushes
	void handleBushCollision() {
		// Stop movement and slow down the player
		speed = (std::max)(speed - (speed/2), 0.0);  // Slow down but don't go below 0

		// Deactivate the bush (disappear)
		for (auto& bush : bushes) {
			GLdouble distance = sqrt(pow(x - bush.x, 2) + pow(z - bush.z, 2));
			if (distance < bush.radius) {
				bush.isActive = false;  // Mark bush as inactive
				break;  // Exit after finding the first collision
			}
		}
	}

	// Check if player is colliding with any fuel can
	bool isCollidingWithFuel() {
		for (auto& fuelCan : fuelCans) {
			if (fuelCan.isActive) {  // Only check active fuel cans
				GLdouble distance = sqrt(pow(x - fuelCan.x, 2) + pow(z - fuelCan.z, 2));
				if (distance < fuelCan.radius) {
					return true;  // Player is colliding with a fuel can
				}
			}
		}
		return false;
	}
	void startBoost() {
		isBoostActive = true;
		boostStartTime = std::chrono::steady_clock::now();  // Record the time when boost starts
	}

	void handleFuelCollision() {
		// Deactivate the fuel can (it disappears)
		for (auto& fuelCan : fuelCans) {
			GLdouble distance = sqrt(pow(x - fuelCan.x, 2) + pow(z - fuelCan.z, 2));
			if (distance < fuelCan.radius && fuelCan.isActive) {
				fuelCan.isActive = false;  // Mark the fuel can as collected
				startBoost();  // Start the speed boost
				break;  // Exit after finding the first collision
			}
		}
	}




	////////////////////////////////////////////////////////////
	
	bool isCollidingWithBigBushes() {
		for (auto& bush : bigBushes) {
			GLdouble distance = sqrt(pow(x - bush.x, 2) + pow(z - bush.z, 2));
			if (distance < bush.radius) {
				return true;
			}
		}
		return false;
	}

	void handleBigBushCollision() {
		speed = 0;
		GLdouble adjustment = 0.1;
		x -= adjustment * cos(DEG2RAD(-r));
		z -= adjustment * sin(DEG2RAD(-r));
	}
	/////////////////////////////////////////////////////////////////////
	

	bool isCollidingWithGangMember() {
		for (const auto& gangMember : gangMembers) {
			if (gangMember.isActive && gangMember.collisionState == 0) {
				GLdouble distance = sqrt(pow(x - gangMember.x, 2) + pow(z - gangMember.z, 2));
				if (distance < 2.0) {  // Adjust this value based on your desired collision radius
					return true;

				}
			}
		}
		return false;
	}




	// Update the Player class's handleGangMemberCollision method
	void Player::handleGangMemberCollision() {
		for (auto& gangMember : gangMembers) {
			if (gangMember.isActive && gangMember.collisionState == 0) {
				GLdouble distance = sqrt(pow(x - gangMember.x, 2) + pow(z - gangMember.z, 2));
				if (distance < 2.0) {


					Vector playerPosition(x, y, z);
					gangMember.handleCollision(playerPosition);
					speed = 0;  // Stop the player's car
					break;  // Exit after handling the first collision
				}
			}
		}
	}

	bool checkAllGangMembersDefeated() {
		for (const auto& gangMember : gangMembers) {
			if (gangMember.isActive) {
				return false;
			}
		}
		return true;
	}



	void update() {

		// Check if boost time has elapsed
		if (isBoostActive) {
			auto currentTime = std::chrono::steady_clock::now();
			auto elapsedTime = std::chrono::duration_cast<std::chrono::seconds>(currentTime - boostStartTime).count();

			if (elapsedTime >= 3) {  // Boost lasts for 3 seconds
				isBoostActive = false;  // End the boost
				speed = maxSpeed;  // Reset speed back to normal
			}
		}
		// Apply boost speed if boost is active
		if (isBoostActive) {
			speed = boostedSpeed;  // Apply boosted speed during the boost period
		}
		
		GLdouble dir = isInWall();

		if (isCollidingWithHouse() && level == 2) {
			handleHouseCollision();
		}
		else if (isCollidingWithTrees() && level == 2) {
			handleTreeCollision();
		}
		else if (isCollidingWithBushes() && level == 2) {
			handleBushCollision();
		}
		else if (isCollidingWithFuel() && level == 2) {
			handleFuelCollision();
		}
		else if (isCollidingWithBigBushes() && level == 2) {
			handleBigBushCollision();
		}
		else if (isCollidingWithGangMember() && level == 2) {
			handleGangMemberCollision();
		}
		else if (dir != 0) {
			handleCollision(dir);
		}
		else {
			GLdouble newX = x + speed * cos(DEG2RAD(-r));
			GLdouble newZ = z + speed * sin(DEG2RAD(-r));

			// Check if the new position is valid (within level boundaries)
			if (newX >= -80 && newX <= 80 && newZ >= -80 && newZ <= 80) {
				x = newX;
				z = newZ;
			}
			else {
				speed = 0;
			}
		}

		updateCamera();
	}


	void updateHeadlights() {
		// Calculate headlight positions
		float offsetForward = 1.5f;
		float offsetSide = 0.5f;
		float headlightHeight = 0.5f;

		Vector headlightLeft(
			x + offsetForward * cos(DEG2RAD(-r)) - offsetSide * sin(DEG2RAD(-r)),
			y + headlightHeight,
			z + offsetForward * sin(DEG2RAD(-r)) + offsetSide * cos(DEG2RAD(-r))
		);

		Vector headlightRight(
			x + offsetForward * cos(DEG2RAD(-r)) + offsetSide * sin(DEG2RAD(-r)),
			y + headlightHeight,
			z + offsetForward * sin(DEG2RAD(-r)) - offsetSide * cos(DEG2RAD(-r))
		);


		setupHeadlight(GL_LIGHT1, headlightLeft, r);
		setupHeadlight(GL_LIGHT2, headlightRight, r);
	}

	void setupHeadlight(GLenum light, const Vector& position, GLdouble rotation) {
		// Light position
		GLfloat lightPosition[] = { position.x, position.y, position.z, 1.0f };

		// Light direction (pointing forward)
		GLfloat lightDirection[] = {
		cos(DEG2RAD(-rotation)),
		-0.2f, // Slight downward angle
		sin(DEG2RAD(-rotation))
		};

		// Light properties
		GLfloat ambient[] = { 0.5f, 0.5f, 0.0f, 1.0f };
		GLfloat diffuse[] = { 1.0f, 1.0f, 0.0f, 1.0f };
		GLfloat specular[] = { 1.0f, 1.0f, 0.0f, 1.0f };

		glEnable(light);
		glLightfv(light, GL_POSITION, lightPosition);
		glLightfv(light, GL_SPOT_DIRECTION, lightDirection);
		glLightfv(light, GL_AMBIENT, ambient);
		glLightfv(light, GL_DIFFUSE, diffuse);
		glLightfv(light, GL_SPECULAR, specular);
		glLightf(light, GL_SPOT_CUTOFF, 30.0f); // 30-degree cone
		glLightf(light, GL_SPOT_EXPONENT, 20.0f); // Focus intensity
	}

	void accelerate() {
		speed = (std::min)(speed + acceleration, maxSpeed);
	}

	void decelerate() {
		speed = (std::max)(speed - deceleration, -maxSpeed / 2);
	}

	void brake() {
		speed = 0;
	}

	void turn(double angle) {
		if (std::abs(speed) > 0.0) {
			r -= angle * turnSpeed * (speed / maxSpeed);
			r = fmod(r, 360.0);
		}
	}

	void updateCamera() {
		if (isFirstPerson) {

			float offsetForward = 0.3;
			float offsetUpward = -1.3;

			camera.Eye = Vector(
				x + offsetForward * cos(DEG2RAD(-r)),
				y + offsetUpward,
				z + offsetForward * sin(DEG2RAD(-r))
			);
			camera.At = Vector(
				x + cos(DEG2RAD(-r)),
				y + offsetUpward,
				z + sin(DEG2RAD(-r))
			);
		}
		else {

			float offsetBackward = -6.0f;
			float offsetUpward = 3.0f;

			camera.Eye = Vector(
				x + offsetBackward * cos(DEG2RAD(-r)),
				y + offsetUpward,
				z + offsetBackward * sin(DEG2RAD(-r))
			);
			camera.At = Vector(
				x,
				y + 1.5f,
				z
			);
		}
		camera.Up = Vector(0, 1, 0);
	}

	void toggleView() {
		isFirstPerson = !isFirstPerson;
		updateCamera();
	}

	void handleCollision(GLdouble dir) {
		speed = 0;
		GLdouble adjustment = 0.1;
		switch (static_cast<int>(dir)) {
		case 1: x += adjustment; break;
		case 2: x -= adjustment; break;
		case 3: z += adjustment; break;
		case 4: z -= adjustment; break;
		}
	}




	void draw() {
		glPushMatrix();
		glTranslated(x, 0, z);
		glRotated(r + 180, 0, 1, 0);
		glPushMatrix();
		glRotated(-90, 0, 1, 0);
		glScaled(1, 1, 1);
		car.Draw();
		glPopMatrix();
		glEnable(GL_TEXTURE_2D);
		glPushMatrix();
		glEnable(GL_TEXTURE_2D);
		glTranslated(-1, 1, -0.3);
		if (!isFirstPerson) glTranslated(.5, -.2, -.3);
		glRotated(180, 0, 1, 0);
		//glScaled(.01, .01, .01);
		glDisable(GL_TEXTURE_2D);
		glPopMatrix();

		// Draw the golden circle if the condition is met
		if ((collectedCoin || collectedBullet) && displayRing) {
			// Check if it's the first frame to draw the ring and record the start time
			if (ringStartTime == std::chrono::steady_clock::time_point()) {
				ringStartTime = std::chrono::steady_clock::now();
			}

			// Calculate the elapsed time
			auto currentTime = std::chrono::steady_clock::now();
			auto elapsedTime = std::chrono::duration_cast<std::chrono::seconds>(currentTime - ringStartTime).count();

			// Update the rotation angle based on elapsed time
			ringRotation = static_cast<float>(elapsedTime) / 1000.0f * 360.0f;

			// Draw the ring only if less than 3 seconds have passed
			if (elapsedTime < 5) {
				glPushMatrix();
				glColor3f(1, 1, 0.2);  // Golden color
				glTranslated(0, 3.5, 0);
				glRotatef(90, 1, 0, 0);
				glRotatef(ringRotation, 0, 1, 0);
				// Draw a torus (ring)
				glutSolidTorus(0.05, 0.3, 30, 20);  // Adjust inner and outer radius as needed
				glPopMatrix();
			}
			// Reset the timestamp when the condition is not met
			else {
				ringStartTime = std::chrono::steady_clock::time_point();
				displayRing = false;
			}
		}
		glPopMatrix();

	}




	int isInWall() {
		GLdouble radius = 1;
		GLdouble l; GLdouble w;

		if (level == 1) {
			std::vector<std::pair<GLdouble, GLdouble>> box = {
				{2.5,0},{-10,1},{-4,2},{-22.5,0},{-25.5,1},{-32,0}
			};
			for (const auto& boxs :box ) {
				GLdouble boxx = boxs.first;
				GLdouble boxy = boxs.second;


				if (abs(boxx - x) <= square(1.5) && abs(boxy - z) <= square(1.5)) {
					GLdouble dirX = (boxx - x);
					GLdouble dirZ = (boxy - z);


					if (boxx + 2 / 2.0 > x && x > boxx - 0.5 / 2.0) {
						return (dirZ >= 0) ? 4 : 1;
					}

					else if (boxy + 0.5 / 2.0 > z && z > boxy - 0.5 / 2.0) {
						return (dirX >= 0) ? 2 : 1;
					}
				}
			}

			std::vector<std::pair<GLdouble, GLdouble>> walls = {

			 {-36, -12},
			 {-36, -9},
			 {-36, -6},
			 {-36, -3},
			 {-36, 0},
			 {-36, 3},
			 {-36, 6},
			 {-36, 9},
			 {-36, 12},
			 {-36, 15},
			 {-36, 18},
			 {-36, 21},
			 {-36, 24},
			 {-36, 27},
			 {-36, 28},
			 {-36, 31},
			 {-36, 34},
			 {-36, 37},



			 {-18, -12},
			 {-18, -9},
			 {-18, -6},
			 {-18, -3},
			 {-18, 0},
			 {-18, 3},
			 {-18, 6},
			 {-18, 9},
			 {-18, 12},
			 {-18, 15},
			 {-18, 18},
			 {-18, 21},
			 {-18, 24},
			 {-18, 27},
			 {-18, 28},
			 {-18, 31},
			 {-18, 34},
			 {-18, 37},




			 {10, -12},
			 {10, -9},
			 {10, -6},
			 {10, -3},
			 {10, 0},
			 {10, 3},
			 {10, 6},
			 {10, 9},
			 {10, 12},
			 {10, 15},
			 {10, 18},
			 {10, 21},
			 {10, 24},
			 {10, 27},
			 {10, 28},
			 {10, 31},
			 {10, 34},
			 {10, 37}
			};


			for (const auto& wall : walls) {
				GLdouble wallX = wall.first;
				GLdouble wallZ = wall.second;


				if (abs(wallX - x) <= 5 && abs(wallZ - z) <= 5) {
					GLdouble dirX = (wallX - x);
					GLdouble dirZ = (wallZ - z);


					if (wallX + 2 / 2.0 > x && x > wallX - 0.5 / 2.0) {
						return (dirZ >= 0) ? 4 : 3;
					}

					if (wallZ + 0.5 / 2.0 > z && z > wallZ - 0.5 / 2.0) {
						return (dirX >= 0) ? 2 : 1;
					}
				}
			}
		}
	
		return 0;
	}

};



Player player = Player(-3, 2.35, -20, -90);



// Assuming GangMember class definition exists, and a method for rendering
///////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////


// List to store the gang members
GangMember gangMembers[4] = {
	GangMember(0.0, 0.0),
	GangMember(0.0, 0.0),
	GangMember(0.0, 0.0),
	GangMember(0.0, 0.0)
};

// Function to check if a position is too close to any existing object (bushes, trees, fuel cans)
bool isPositionValid(GLdouble x, GLdouble z) {
	
	// Define the house boundaries (adjust as needed based on your house model)
	GLdouble houseMinX = -13, houseMaxX = 2.5; // Example X boundaries of the house
	GLdouble houseMinZ = -12.5, houseMaxZ = 1.5; // Example Z boundaries of the house

	// Check if the position collides with the house
	if (x >= houseMinX && x <= houseMaxX && z >= houseMinZ && z <= houseMaxZ) {
		return false; // Position is invalid because it collides with the house
	}

	
	// Check distance from bushes
	for (auto& bush : bushes) {
		if (bush.isActive) {
			GLdouble distance = sqrt(pow(x - bush.x, 2) + pow(z - bush.z, 2));
			if (distance < bush.radius + 2.0) {  // A small margin to ensure distance
				return false;
			}
		}
	}

	// Check distance from trees
	for (auto& tree : trees) {
		GLdouble distance = sqrt(pow(x - tree.x, 2) + pow(z - tree.z, 2));
		if (distance < tree.radius + 2.0) {  // A small margin to ensure distance
			return false;
		}
	}

	// Check distance from fuel cans
	for (auto& fuelCan : fuelCans) {
		GLdouble distance = sqrt(pow(x - fuelCan.x, 2) + pow(z - fuelCan.z, 2));
		if (distance < fuelCan.radius + 2.0) {  // A small margin to ensure distance
			return false;
		}
	}

	// Check distance from big bushes
	for (auto& bigBush : bigBushes) {
		GLdouble distance = sqrt(pow(x - bigBush.x, 2) + pow(z - bigBush.z, 2));
		if (distance < bigBush.radius + 2.0) {  // A small margin to ensure distance
			return false;
		}
	}
	// Check distance from other gang members (at least 5 units away)
	for (auto& gangMember : gangMembers) {
		if (gangMember.isActive) {
			GLdouble distance = sqrt(pow(x - gangMember.x, 2) + pow(z - gangMember.z, 2));
			if (distance < 5.0) {  // Ensure that the new position is at least 5 units away from existing gang members
				return false;
			}
		}
	}

	return true;  // Position is valid
}

// Function to randomly spawn gang members
void spawnGangMembers() {
	srand(time(0));  // Initialize random seed
	player.gangMembers.clear();  // Clear existing gang members

	for (int i = 0; i < 4; ++i) {
		GLdouble randX, randZ;
		do {
			randX = (rand() % 61) - 30;  // Random value between -30 and 30
			randZ = (rand() % 61) - 30;  // Random value between -30 and 30
		} while (!isPositionValid(randX, randZ));

		player.gangMembers.emplace_back(randX, randZ);
	}
}

///////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////


























class PowerUp {
public:
	Vector pos;
	bool active;
	PowerUp(Vector _pos) : pos(_pos), active(true) {}
	void draw() {
		if (active) {
			glPushMatrix();
			glTranslatef(-4, 0.9, 15);
			glScalef(0.25f, 0.9f, 0.25f);
			glRotatef(rotation, 0, 1, 0);
			nitro.Draw(); // Assuming this is a valid model
			glPopMatrix();
		}
	}
	bool collect() {
		if (active && getDistanceFromCenter(player.x, player.y, player.z, pos) < square(2)) {
			active = false;     // Mark it as collected
			return true;       // Indicates that it was collected
		}
		return false; // Not collected
	}
};
PowerUp powerUp(Vector(-4, 0.9, 15)); // Match with the drawn position
float originalSpeed = player.speed; // Store original speed
bool speedBoostActive = false; // Flag for speed boost
std::chrono::steady_clock::time_point speedBoostStartTime;





class targett {
public:
	Vector pos;
	int type;
	bool hit;
	targett(Vector _pos, int _type, bool _hit) : pos(_pos), type(_type), hit(_hit) {}
	void draw() {
		if (pos.y < -90) {
			return;
		}
		glPushMatrix();
		glTranslated(pos.x, 1, pos.z);
		if (!hit) {
			glRotated(180, 0, 1, 0);
		}
		else {
			glRotated(270, 1, 0, 0); 
	

		}
		glScaled(1, 1, 1);
		model_target.Draw();
		glPopMatrix();
	}

	void pickUp() {
		// Check if the player is close enough to collect the target
		if (getDistanceFromCenter(player.x, player.y, player.z, pos) < square(1)) {
			pos = Vector(pos.x, pos.y, pos.z + 2);  // Move "picked up" item below the ground
			if (hit) {
				pos = Vector(pos.x, -50, pos.z + 2);
			}
			else {
				numtargets += 1;
			}
			hit = true;
			collectedBullet = true;
			displayRing = true;        // Trigger ring display

		}
	}
};



targett target1 = targett(Vector(-4, 2, 13), 0, false),
target2 = targett(Vector(-30, 2, 0), 0, false);







void playerUpdate(int x) {
	player.update();
	glutTimerFunc(20, playerUpdate, 0);
}



void drawBox() {
	glEnable(GL_TEXTURE_2D);
	glBindTexture(GL_TEXTURE_2D, tex_box.texture[0]);
	glBegin(GL_QUADS);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glEnd();
	glDisable(GL_TEXTURE_2D);
};



bool areGangMembersRemaining() {
	if (level == 1) {
		// In level 1, check if all targets have been hit
		return numtargets < 2;
	}
	else if (level == 2) {
		// In level 2, check if any gang members are still active
		for (const auto& gangMember : player.gangMembers) {
			if (gangMember.isActive) {
				return true;
			}
		}
	}
	return false;
}




void LoadAssets()
{
	//model_1.Load("Models/Jeep/Jeep_Renegade_2016.3ds");
	model_target.Load("Models/house/gta.3ds");
	model_power.Load("Models/untitled.3ds");
	building.Load("Models/building111/Small_Building_1.3ds");
	lamp.Load("Models/lamp/lamp.3ds");
	nitro.Load("Models/nitro/untitle55d.3ds");



	///envioment 2
	model_house.Load("Models/house/uploads_files_673989_model_dom_2.3DS");

	model_tree1.Load("Models/tree/hemlock.3ds");
	model_bush.Load("Models/bush/Bush2.3ds");
	model_Bigbush.Load("Models/bush/bush.3DS");
	model_CJ.Load("Models/tree/cj.3ds");
	fuel.Load("Models/fuel/jerrycan.3DS");
	car.Load("Models/car/car2.3ds");

	// Loading texture files
	//tex_bush.Load("Models/bush/bush_text.bmp");
	tex_ground.Load("Textures/ground.bmp");
	leve12Ground.Load("Textures/ground1.bmp");
	tex_ground.Load("Textures/abcpav.bmp");
	tex_box.Load("Textures/blueplank.bmp");
	loadBMP(&tex, "Textures/blu-sky-3.bmp", true);
}

void updatee() {
	rotation += 0.001;
	printf("nn%d", realtime);
	if (scaleTarget >= 0.15)
		scaleTarget -= 0.001;
	else
		scaleTarget += 0.001;
	if (powerUp.collect()) {
		std::string winStr = "powerup collected ";
		originalSpeed = player.speed; // Store original speed
		player.speed = player.topspeed; // Double the speed
		speedBoostActive = true; // Activate the speed boost
		speedBoostStartTime = std::chrono::steady_clock::now(); // Start timer
	}

	// Check if speed boost duration has elapsed
	if (speedBoostActive) {
		auto currentTime = std::chrono::steady_clock::now();
		auto elapsedTime = std::chrono::duration_cast<std::chrono::seconds>(currentTime - speedBoostStartTime).count();
		if (elapsedTime > 3) { 
			player.speed = originalSpeed; // Revert back to original speed
			speedBoostActive = false; // Deactivate speed boost
		}
	}
}

void RenderGround()
{
	glColor3f(0.6, 0.6, 0.6);
	glEnable(GL_TEXTURE_2D);
	if (level == 1) glBindTexture(GL_TEXTURE_2D, tex_ground.texture[0]);

	else {

		glBindTexture(GL_TEXTURE_2D, leve12Ground.texture[0]);
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
		/*glEnable(GL_TEXTURE_2D);*/
	};


	glPushMatrix();


	glBegin(GL_QUADS);
	glNormal3f(0, 1, 0);

	// Bottom-left corner
	glTexCoord2f(0, 0);
	glVertex3f(-200, 0, -200);

	// Bottom-right corner
	glTexCoord2f(50, 0);
	glVertex3f(200, 0, -200);

	// Top-right corner
	glTexCoord2f(50, 50);
	glVertex3f(200, 0, 200);

	// Top-left corner
	glTexCoord2f(0, 50);
	glVertex3f(-200, 0, 200);

	glEnd();
	glPopMatrix();



	glColor3f(1, 1, 1);
}


void setUpFirstLevel() {
	glEnable(GL_TEXTURE_2D);
	glPushMatrix();
	glScaled(1, 1, 1);
	glBindTexture(GL_TEXTURE_2D, tex);
	glPopMatrix();
	RenderGround();


	powerUp.draw();




	glPushMatrix();
	glTranslatef(7, -1, -12);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(7, -1, -6);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(7, -1, 0);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(7, -1, 6);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(7, -1, 12);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(7, -1, 18);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();
	glPushMatrix();
	glTranslatef(7, -1, 24);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();
	glPushMatrix();
	glTranslatef(7, -1, 30);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-15, -1, -12);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-15, -1, -6);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-15, -1, 0);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-15, -1, 6);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-15, -1, 12);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-15, -1, 18);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-15, -1, 24);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-15, -1, 30);
	glScalef(0.2f, 0.5f, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	lamp.Draw();
	glPopMatrix();




	glPushMatrix();
	glTranslatef(2.5, 0, 0);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-10, 0, 1);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-4, 0, 2);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-22.5, 0, 0);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-25.5, 0, 1);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-32, 0, 0);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(10, 2, 10);
	glScalef(0.2f, 0.5, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	model_power.Draw();
	glPopMatrix();




	//right
	glPushMatrix();
	glTranslatef(-36, 0, -12);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-36, 0, -9);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-36, 0, -6);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, -3);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 0);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-36, 0, 3);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 6);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 9);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 12);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 15);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 18);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 21);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 24);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-36, 0, 27);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-36, 0, 28);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-36, 0, 31);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-36, 0, 34);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-36, 0, 37);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	//middle
	glPushMatrix();
	glTranslatef(-18, 0, -12);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-18, 0, -9);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-18, 0, -6);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, -3);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 0);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-18, 0, 3);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 6);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 9);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 12);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 15);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 18);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 21);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 24);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-18, 0, 27);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-18, 0, 28);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(-18, 0, 31);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-18, 0, 34);
	glScalef(1, 2.5f, 1.0f);

	building.Draw();
	glPopMatrix();



	glPushMatrix();
	glTranslatef(-18, 0, 37);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();






	////left buildings
	glPushMatrix();
	glTranslatef(10, 0, -12);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, -9);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, -6);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, -3);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 0);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 3);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 6);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 9);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 12);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 15);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 18);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 21);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 24);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 27);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 28);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 31);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 34);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10, 0, 37);
	glScalef(1, 2.5f, 1.0f);
	building.Draw();
	glPopMatrix();

















	powerUp.draw();



	target1.draw();
	target1.pickUp();
	target2.draw();
	target2.pickUp();
	
	gameReady = true;

	glDisable(GL_TEXTURE_2D);
}

void refresh(int) { // 100 frames per second
	glutPostRedisplay();
	glutTimerFunc(20, refresh, 0);
}

bool spawnedAlready = false;
void setUpSecondLevel() {
	glEnable(GL_TEXTURE_2D);
	glBindTexture(GL_TEXTURE_2D, tex);
	RenderGround();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(25, 6.7, 30);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-30, 6.7, -30);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-30, 6.7, 21);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(30, 6.7, -30);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(5, 6.7, -30);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(30, 6.7, 0);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();


	// Draw Tree Model
	glPushMatrix();
	glTranslatef(0, 6.7, 25);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-30, 6.7, 0);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(7, 6.7, 8);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-7, 6.7, 8);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(10, 6.7, -8);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-15, 6.7, -16);
	glScalef(5, 5, 5);
	model_tree1.Draw();
	glPopMatrix();


	// Draw Bush Models
	for (auto& bush : bushes) {
		if (bush.isActive) {  // Only draw active bushes
			glPushMatrix();
			glTranslatef(bush.x, 0.3, bush.z);
			glScalef(0.001, 0.0025, 0.001);
			glScalef(0.5, 0.5, 0.5);
			model_bush.Draw();
			glPopMatrix();
		}
	}
	rotAngle += 5;
	
	for (auto& fuelCan : fuelCans) {
		if (fuelCan.isActive) {
			glPushMatrix();
			glTranslatef(fuelCan.x, 0, fuelCan.z);
			glScalef(0.02, 0.02, 0.02);
			glRotatef(rotAngle, 0, 1, 0);
			fuel.Draw();  // Draw the fuel can
			glPopMatrix();
		}
	}
	

	


	//// Draw  Big Bush Model
	glPushMatrix();
	glTranslatef(-9, -3, -12.3);
	glScalef(0.04, 0.1, 0.04);
	model_Bigbush.Draw();
	glPopMatrix();

	//// Draw  Big Bush Model
	glPushMatrix();
	glTranslatef(-3.5, -3, -1.2);
	glScalef(0.04, 0.1, 0.04);
	model_Bigbush.Draw();
	glPopMatrix();
	//////////////////////////////////
	if (!spawnedAlready) {
		spawnGangMembers();
		spawnedAlready = true;
	}
	for (auto& gangMember : player.gangMembers) {
		gangMember.update();
		gangMember.draw();
	}
	


	// Draw house Model
	glPushMatrix();

	glTranslatef(0, -0.15, 0);

	glScalef(0.025, 0.04, 0.025);


	glRotatef(0.f, 1, 0, 0);
	model_house.Draw();
	glPopMatrix();
	gameReady = true;

	glDisable(GL_TEXTURE_2D);
}



void Mouse(int button, int state, int x, int y) {
	if (state == GLUT_DOWN) {
		switch (button) {
		case GLUT_LEFT_BUTTON:
		case GLUT_RIGHT_BUTTON:
			player.toggleView();
			break;
		}
	}
}


void Keyboard(unsigned char key, int x, int y) {
	float d = 0.2;
	Vector gunVector = Vector(player.x - 0.5 * sin(DEG2RAD(player.r)), 2, player.z - .5 * cos(DEG2RAD(player.r)));
	switch (key) {
	case 'w':
		player.accelerate();
		break;
	case 's':
		player.decelerate();
		break;
	case 'a':
		player.turn(-1);
		break;
	case 'd':
		player.turn(1);
		break;
	case 'm':
		player.brake();
		break;
	case 'i':
		player.camera.Eye.y += .1;
		break;
	case 'k':
		player.camera.Eye.y -= .1;
		break;
	case 'j':
		player.camera.Eye.x += .1;
		break;
	case 'l':
		player.camera.Eye.x -= .1;
		break;
	case GLUT_KEY_ESCAPE:
		exit(EXIT_SUCCESS);
		/*case ' ':
		player.teleport();
		break;*/
	case ']':
		hasBlue = true;
		hasRed = true;
		level = 2;
		setUpSecondLevel();
		player.x = -15;
		player.z = 0;
		player.r = 180;
		break;
	}

}







bool ending = false;


void sunlight(float intensity) {
	glEnable(GL_LIGHTING);
	glEnable(GL_LIGHT0);

	GLfloat light_position[] = { 0.0, 5.0, 0.0, 1.0 };
	glLightfv(GL_LIGHT0, GL_POSITION, light_position);

	GLfloat ambientLight[] = { (2.0f * intensity), (2.0f * intensity), (2.0f * intensity), 1.0f };
	glLightfv(GL_LIGHT0, GL_AMBIENT, ambientLight);

	GLfloat diffuseLight[] = { intensity * 2.0f, intensity * 2.0f, intensity * 2.0f, 1.0f };
	glLightfv(GL_LIGHT0, GL_DIFFUSE, diffuseLight);

	GLfloat specularLight[] = { 0.5f, 0.5f, 0.5f, 1.0f };
	glLightfv(GL_LIGHT0, GL_SPECULAR, specularLight);
}



float calculateIntensity(float time) {
	float cycleTime = fmod(time, 30.0f);
	float mappedTime = 6.0f + cycleTime * 0.4f;
	float normalizedTime = (mappedTime - 6.0f) / 12.0f;

	float sineIntensity = std::sin(DEG2RAD(normalizedTime * 180.0f));
	return 0.05f + 0.6f * sineIntensity;
}




void decrementRealtime() {
	static auto startTime = std::chrono::steady_clock::now();

	// Calculate the elapsed real-time
	auto endTime = std::chrono::steady_clock::now();
	auto elapsedSeconds = std::chrono::duration_cast<std::chrono::seconds>(endTime - startTime).count();

	// Decrement real-time based on the elapsed real-time
	if (realtime != 0)
		realtime = 5 - static_cast<int>(elapsedSeconds);
	else
		realtime = 0;
}

int last = 0;


void renderBitmapString(const char* str, float x, float y) {
	glDisable(GL_LIGHTING);
	glMatrixMode(GL_PROJECTION);
	glPushMatrix();
	glLoadIdentity();
	gluOrtho2D(0, WIDTH, 0, HEIGHT);
	glMatrixMode(GL_MODELVIEW);
	glPushMatrix();
	glLoadIdentity();

	glRasterPos2f(x, y);

	while (*str) {
		glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, *str);
		++str;
	}
	glEnable(GL_LIGHTING);
	glMatrixMode(GL_PROJECTION);
	glPopMatrix();
	glMatrixMode(GL_MODELVIEW);
	glPopMatrix();

}

void drawInfoBox(int timeRemaining, int gangMembersLeft) {
	glDisable(GL_LIGHTING);
	glMatrixMode(GL_PROJECTION);
	glPushMatrix();
	glLoadIdentity();
	gluOrtho2D(0, WIDTH, 0, HEIGHT);
	glMatrixMode(GL_MODELVIEW);
	glPushMatrix();
	glLoadIdentity();

	// Draw the box
	glColor4f(0.0f, 0.0f, 0.0f, 0.5f);  // Semi-transparent black
	glBegin(GL_QUADS);
	glVertex2f(WIDTH - 310, HEIGHT - 10);
	glVertex2f(WIDTH - 50, HEIGHT - 10);
	glVertex2f(WIDTH - 50, HEIGHT - 90);
	glVertex2f(WIDTH - 310, HEIGHT - 90);
	glEnd();

	// Draw the text
	glColor3f(1.0f, 1.0f, 1.0f);  // White text
	char buffer[100];
	sprintf(buffer, "Time remaining: %d", timeRemaining);
	renderBitmapString(buffer, WIDTH - 290, HEIGHT - 40);
	sprintf(buffer, "Gang members left: %d", gangMembersLeft);
	renderBitmapString(buffer, WIDTH - 290, HEIGHT - 80);

	glMatrixMode(GL_PROJECTION);
	glPopMatrix();
	glMatrixMode(GL_MODELVIEW);
	glPopMatrix();
	glEnable(GL_LIGHTING);
}

/// //////////////////////////////////

void myDisplay(void)
{
	glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
	float intensity = calculateIntensity(realtime);

	sunlight(intensity);
	setupCamera();

	// Render skybox
	glPushMatrix();
	GLUquadricObj* qobj;
	qobj = gluNewQuadric();
	glTranslated(0, 0, 0);
	glRotated(90, 1, 0, 1);
	glBindTexture(GL_TEXTURE_2D, tex);
	gluQuadricTexture(qobj, true);
	gluQuadricNormals(qobj, GL_SMOOTH);
	gluSphere(qobj, 500, 500, 500);
	gluDeleteQuadric(qobj);
	glPopMatrix();

	bool gameOver = false;

	if (realtime <= 0 && areGangMembersRemaining()) {
		/*if (!gameLostSoundPlayed) {
			gamelose.play();
			gamelose.setVolume(25);
			gameLostSoundPlayed = true;
		}*/
		showGameLostScreen();
		gameOver = true;
	}
	else if ((level == 2 && player.checkAllGangMembersDefeated())) {
		/*if (!gamewinsoundplayed) {
			gamewin.play();
			gamewin.setVolume(25);
			gamewinsoundplayed = true;
		}*/
		showGameWonScreen();
		gameOver = true;
	}
	if (!gameOver) {
		// Render game environment
		if (level == 1 && !transitioningToLevel2) {
			setUpFirstLevel();
			if (numtargets == 2) {
				// Start transition to level 2
				numtargets == 0; 
				transitioningToLevel2 = true;
				transitionStartTime = std::chrono::high_resolution_clock::now();
			}
		}
		else if (transitioningToLevel2) {
			printf("testinggggggg");
			// Calculate elapsed time
			auto currentTime = std::chrono::high_resolution_clock::now();
			auto elapsedTime = std::chrono::duration_cast<std::chrono::seconds>(currentTime - transitionStartTime).count();

			if (elapsedTime < 4) {
				showTransitionScreen();
			}
			else {
				// Finish transition
				transitioningToLevel2 = false;
				level = 2; // Ensure level is properly set
				setUpSecondLevel();
			}
		}
		else {
			setUpSecondLevel();
			int gangMembersLeft = 0;
			for (const auto& gangMember : player.gangMembers) {
				if (gangMember.isActive) {
					gangMembersLeft++;
				}
			}
			drawInfoBox(realtime, gangMembersLeft);
		}
		player.draw();

		// Check for level completion
		if (!level1Passed && level == 1) {
			if (abs(player.x + 18) < 2 && abs(player.z - 17) < 2) {
				level1Passed = true;
			}
		}

		// Render HUD
		glDisable(GL_LIGHTING);
		glMatrixMode(GL_PROJECTION);
		glPushMatrix();
		glLoadIdentity();
		glOrtho(0, WIDTH, 0, HEIGHT, -1, 1);
		glMatrixMode(GL_MODELVIEW);
		glPushMatrix();
		glLoadIdentity();

		glColor3f(1, 1, 1);

		// Display hits
		std::string hitsStr = "Hits: " + std::to_string(numtargets);
		renderBitmapString(hitsStr.c_str(), 30, 910);

		// Display level
		std::string levelStr = "Level: " + std::to_string(level);
		renderBitmapString(levelStr.c_str(), 30, 970);

		// Display time
		std::string timeStr = "Time: " + std::to_string(realtime);
		renderBitmapString(timeStr.c_str(), 30, 1030);

		glMatrixMode(GL_PROJECTION);
		glPopMatrix();
		glMatrixMode(GL_MODELVIEW);
		glPopMatrix();
		glEnable(GL_LIGHTING);

		// Update real-time
		if (!win && !lose) {
			decrementRealtime();
		}

		
	}
	glutSwapBuffers();
	glFlush();
	
}//////////////////////


void setupCamera() {
	glMatrixMode(GL_PROJECTION);
	glLoadIdentity();
	gluPerspective(90, WIDTH / HEIGHT, 0.001, 1000);
	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();
	player.camera.look();
	player.updateHeadlights();
}

void main(int argc, char** argv)
{   
	

	/*if (!gamewinBuffer.loadFromFile("H:\\guc\\Semester 6&7 Courses\\Final Project\\CarVsGang_TEAM\\Sounds\\whip.wav")) {
		printf("cant load file");
	}
	else {
		gamewin.setBuffer(gamewinBuffer);
	}


	if (!gameloseBuffer.loadFromFile("H:\\guc\\Semester 6&7 Courses\\Final Project\\CarVsGang_TEAM\\Sounds\\boom.wav")) {
		printf("cant load file");
	}
	else {
		gamelose.setBuffer(gameloseBuffer);
	}*/


	
	













	glutInit(&argc, argv);
	glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH);
	glutInitWindowSize(WIDTH, HEIGHT);
	glutInitWindowPosition(-150, -150);
	glutCreateWindow(title);
	//glutFullScreen();
	glutSetCursor(GLUT_CURSOR_NONE);

	LoadAssets();
	glutDisplayFunc(myDisplay);
	glutIdleFunc(updatee);
	glutTimerFunc(10, playerUpdate, 0);
	glutTimerFunc(10, refresh, 0);
	glutKeyboardFunc(Keyboard);

	glutMouseFunc(Mouse);
	init();
	glEnable(GL_DEPTH_TEST);
	glEnable(GL_NORMALIZE);
	glEnable(GL_COLOR_MATERIAL);
	glShadeModel(GL_SMOOTH);
	glEnable(GL_DEPTH_TEST);
	glDepthFunc(GL_LEQUAL);
	glutWarpPointer(1919 / 2, 1079 / 2);
	glutMainLoop();
}



